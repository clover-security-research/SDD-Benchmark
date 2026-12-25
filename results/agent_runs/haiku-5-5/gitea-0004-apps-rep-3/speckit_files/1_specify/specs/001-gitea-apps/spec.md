# Feature Specification: Gitea Apps

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "Create the feature specification for the feature described in the product requirements document (PRD): Gitea Apps — installable integrations with their own identity (PRD draft v0.7, 1 December 2026)."

## User Scenarios & Testing *(mandatory)*

<!--
  IMPORTANT: User stories should be PRIORITIZED as user journeys ordered by importance.
  Each user story/journey must be INDEPENDENTLY TESTABLE - meaning if you implement just ONE of them,
  you should still have a viable MVP (Minimum Viable Product) that delivers value.
-->

### User Story 1 - Owner installs an app on selected repositories (Priority: P1)

An organization owner finds an app, reviews what it can do in plain language, chooses which repositories it can reach, and installs it. The app then has its own identity in the organization, and it can act only on the repositories the owner picked.

**Why this priority**: This is the core trust decision of the feature. Without it, no integration can be installed safely, and it addresses the security concern that bots get access to whole organizations.

**Independent Test**: Install an app on two of five repositories in an organization. Verify the install screen lists the app's permissions and events in plain language, and that the app can access the two chosen repositories and no others.

**Acceptance Scenarios**:

1. **Given** a public app and an organization where the user is an owner, **When** the owner opens the app and clicks Install, **Then** the install screen lists every permission and subscribed event in plain language before anything is installed.
2. **Given** the install screen, **When** the owner chooses "Selected repositories" and picks two repositories, **Then** the installation covers exactly those two repositories.
3. **Given** the owner chooses "All repositories", **When** a new repository is created in the organization later, **Then** the app can access the new repository without further action by the owner.
4. **Given** a user who is a member but not an owner of the organization, **When** they open the install screen, **Then** they cannot install the app on that organization.

---

### User Story 2 - App acts as its own bot account (Priority: P1)

An installed app authenticates with a private key it holds and obtains short-lived credentials for one installation. Everything it does appears under its own bot account, which uses no seat and cannot sign in.

**Why this priority**: This replaces machine users with personal tokens, which is the main problem the feature solves. Without it, installations have no identity or credentials to use.

**Independent Test**: Use an installed app's private key to obtain a credential for its installation, then create an issue or release in a covered repository. Verify the author is the app's bot account, that the credential expires after one hour, and that the same credential fails on an uncovered repository.

**Acceptance Scenarios**:

1. **Given** an installed app, **When** it authenticates with its private key, **Then** it can list its installations and obtain a credential for one of them.
2. **Given** a credential for an installation, **When** it is used to create content in a covered repository, **Then** the content is attributed to the app's bot account.
3. **Given** a credential for an installation, **When** it is used on a repository outside the installation's selection, **Then** the request is refused.
4. **Given** a credential issued one hour earlier, **When** it is used, **Then** it is no longer accepted and the app must request a new one.
5. **Given** a credential, **When** it is used for API calls, Git over HTTP, Git LFS or the package registry, **Then** it works on each of these surfaces within the same repository and permission limits.
6. **Given** an app that requests a credential narrowed to some repositories or fewer permissions, **When** the credential is issued, **Then** it carries only the narrowed set, and a request for permissions beyond the installation is refused.
7. **Given** an app whose owner has removed a permission, **When** the app requests a new credential, **Then** the new credential does not carry that permission, and no credential issued before the change keeps it for more than an hour.

---

### User Story 3 - Developer registers an app and its keys (Priority: P1)

A developer with an ordinary account registers an app, sets its permissions and events, and generates the private key needed to authenticate. Any user can register apps under their own account; organization owners can register apps under the organization.

**Why this priority**: Nothing can be installed until an app exists, and the key is the only long-lived secret in the model.

**Independent Test**: Register an app from the settings page, generate a key, download it, and confirm that the app's bot account exists and that the key works to authenticate in User Story 2.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they register an app with a name, homepage, description, webhook URL and secret, callback URL, permissions, events and visibility, **Then** the app and its bot account are created and the app identifier and client credentials are shown.
2. **Given** a registered app, **When** the owner generates a key, **Then** the private key is shown exactly once, and the key is listed afterwards by its fingerprint without its private part.
3. **Given** an app with two active keys, **When** the owner tries to generate a third, **Then** the request is refused until one key is deleted.
4. **Given** a deleted key, **When** the app next authenticates with it, **Then** authentication fails immediately.
5. **Given** an app slug already in use on the instance, **When** a second app tries to use it, **Then** the registration is refused.

---

### User Story 4 - Owner suspends or uninstalls an app at once (Priority: P2)

An organization owner, or on-call owner, stops an app's access to the organization with one action. Suspension can be reversed; uninstalling removes the installation.

**Why this priority**: A misbehaving automated actor must be stoppable immediately. This is the safety valve for the other stories.

**Independent Test**: With an app performing actions in an organization, suspend the installation and verify that the next request using any of its credentials is refused and no further events are delivered. Unsuspend and verify access returns.

**Acceptance Scenarios**:

1. **Given** an active installation, **When** an owner suspends it, **Then** every credential for that installation is refused from that moment on and the app receives no further events for the account.
2. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app's access and event delivery resume, and credentials are issued again on request.
3. **Given** an installation, **When** an owner uninstalls it, **Then** the app loses all access to the account and its installation is removed.
4. **Given** a job already running with a valid credential, **When** the installation is suspended, **Then** the job's next request is refused; the job is not allowed to finish using the suspended access.

---

### User Story 5 - App receives one event stream for all its installations (Priority: P2)

An app subscribes once to the events it needs and receives them for every organization where it is installed. Each delivery says which installation it belongs to, is signed with the app's secret, and can be inspected and redelivered by the owner.

**Why this priority**: Apps that serve many organizations cannot manage a separate hook per organization. The delivery history also supports the on-call and audit needs.

**Independent Test**: Install an app on two organizations, push to a repository in each, and verify that the app receives two signed deliveries with the correct installation identifiers. Redeliver one and verify it is received again.

**Acceptance Scenarios**:

1. **Given** an app subscribed to push and issues, installed on two organizations, **When** a push happens in either organization, **Then** the app receives one delivery for that installation containing an installation identifier and account.
2. **Given** a delivery, **When** the app checks the signature against its webhook secret, **Then** the signature verifies.
3. **Given** the app's settings page, **When** the owner opens recent deliveries, **Then** each delivery's status is listed and the owner can redeliver it.
4. **Given** an installation is created, deleted, suspended, or its repository selection changes, **When** the change happens, **Then** the app is notified even if it did not subscribe to general events.
5. **Given** an event on a repository outside the installation's selection, **When** it occurs, **Then** the app receives no delivery for that installation.

---

### User Story 6 - Developer creates an app from a manifest in one step (Priority: P2)

A developer whose website has a "Create on Gitea" button sends their app definition to the instance, reviews a confirmation page, and confirms. The app is created with its settings, logo and first key, and the developer's site receives the credentials in one exchange.

**Why this priority**: Internal tools teams ship many bots and manual registration is the main barrier. It is a convenience layer on top of User Story 3.

**Independent Test**: Submit a manifest with a logo link that redirects, confirm on the review page, and then exchange the returned code for credentials. Verify the app exists with its logo stored on the instance and the code cannot be used twice.

**Acceptance Scenarios**:

1. **Given** a signed-in developer and a valid manifest, **When** the manifest is submitted, **Then** a confirmation page shows the app exactly as it will be created before anything is created.
2. **Given** the confirmation page, **When** the developer confirms, **Then** the app is created with its first key, and the developer is redirected back with a single-use code valid for 10 minutes.
3. **Given** a valid code, **When** the developer's site exchanges it, **Then** the site receives the app identifier, client credentials, webhook secret and private key.
4. **Given** a code that has already been used or has expired, **When** it is exchanged, **Then** the exchange is refused.
5. **Given** a manifest field that cannot be used (for example a logo that cannot be downloaded), **When** the confirmation page is shown, **Then** the problem is displayed next to that field, together with what the instance received: the HTTP status, the content type and the first 2 KB of the response.
6. **Given** a logo link that redirects, **When** the logo is fetched, **Then** the image is followed through up to five redirects and stored on the instance, so the app directory never loads the image from the third-party host.

---

### User Story 7 - Signed-in user authorizes an app to act for them (Priority: P2)

A user signs in to an app with their own web interface and approves it to act on their behalf. The app can then do things in repositories the user can read and the app is installed on, and the content appears as the user with an app badge.

**Why this priority**: Some integrations, such as release portals, must show who performed an action. It depends on installations (User Story 1).

**Independent Test**: Authorize an app as a user, list repositories through the app, create a release on a repository the user can read and the app covers, and verify the release shows the user as author with a "via" badge.

**Acceptance Scenarios**:

1. **Given** a user who has not authorized an app, **When** they sign in with it, **Then** they see what the app will be allowed to do on their behalf and must approve it.
2. **Given** an authorized app, **When** it lists repositories for the user, **Then** only repositories that are both readable by the user and covered by an installation of the app are listed.
3. **Given** a repository the user can read but no installation of the app covers, **When** the app tries to act on it for the user, **Then** the request is refused.
4. **Given** a user-authorized action (a commit through the API, an issue, a comment, a release, or a review), **When** it is recorded, **Then** the user is shown as author with a "via [app name]" badge.
5. **Given** a user-authorized session, **When** it expires or the user revokes it, **Then** the app can no longer act for that user without a new approval, and a refresh credential valid for 30 days is honoured until revoked or expired.
6. **Given** a user who loses read access to a repository, **When** the app acts for that user, **Then** the repository is no longer reachable through the app.

---

### User Story 8 - Repository admins see and request apps; release and merge bots can be allowed (Priority: P3)

A repository admin sees which apps cover a repository and can ask the organization owners to install one. An app's bot account can be added to branch-protection allowlists so that release and merge automation can push or merge where policy allows.

**Why this priority**: Improves discoverability and gives release and merge automation a supported path. Not required to install and run apps.

**Independent Test**: As a repository admin, open the Apps tab, request an app, and verify that owners get a notification. Add an app's bot to a push allowlist and verify that the bot can push while another user without permission cannot.

**Acceptance Scenarios**:

1. **Given** a repository covered by installations, **When** a repository admin opens repository settings, **Then** the Apps tab lists those installations.
2. **Given** an app not installed on the repository's organization, **When** a repository admin requests it, **Then** the owners receive a notification and can install the app.
3. **Given** an app whose bot is added to a branch-protection push allowlist, **When** the bot pushes through a valid credential, **Then** the push is accepted; the same push by a user not on the allowlist is refused.
4. **Given** an app with "commit statuses and checks: write", **When** it posts a status or check run, **Then** that status or check can be required by branch protection.

---

### User Story 9 - Owners are told when an app changes what it can do (Priority: P3)

When an app owner changes an app's permissions or events, the owners of each installation are notified, and the installation page marks what changed.

**Why this priority**: Keeps owners in control as an app grows. Affects trust, but apps can still work without it.

**Independent Test**: Add a permission to an app with one installation. Verify that the installation's owners receive an in-app and email notification naming the change, and that the installation page marks that line as "Updated".

**Acceptance Scenarios**:

1. **Given** an app with installations, **When** its permissions or events change, **Then** the owners of every installation receive an in-app and email notification that lists the changes.
2. **Given** a changed installation, **When** an owner views its page, **Then** the changed permissions or events are marked "Updated".

---

### User Story 10 - Site administrator suspends an app instance-wide (Priority: P3)

A site administrator suspends an app for the whole instance, for example when it is causing harm across organizations.

**Why this priority**: Operator safety control; rarely used but needed for incident response.

**Independent Test**: Suspend an app from site administration with two active installations. Verify that both stop accepting credentials and receiving events, and that unsuspending restores them.

**Acceptance Scenarios**:

1. **Given** an app with active installations on several accounts, **When** a site administrator suspends it instance-wide, **Then** none of those installations accept credentials or receive events.
2. **Given** an instance-wide suspension, **When** an organization owner tries to unsuspend their installation, **Then** the installation stays suspended until a site administrator lifts the instance-wide suspension.

---

### Edge Cases

- **Credential issued before suspension**: suspension takes effect at once for every credential of the installation (see Assumptions); credentials do not run to their natural expiry.
- **Permission narrowing mid-job**: a job holding a credential keeps its permissions until the credential expires or the app asks for a new one, which is at most one hour.
- **Repository leaves the selection**: after removal from an installation, the app loses access to that repository immediately, and its deliveries for that repository stop.
- **Owner removed from organization**: installations stay in place, but only current owners can change them.
- **Two keys during rotation**: while two keys are active, either can authenticate; deleting one takes effect immediately.
- **Logo host unreachable or too large**: the manifest confirmation page shows the problem with diagnostic details and does not create the app; a logo stored earlier is kept when a later change to the logo URL fails.
- **Manifest code reused or expired**: the second exchange and any exchange after 10 minutes are refused with no credentials returned.
- **App deleted while installed**: installations are removed and credentials stop working.
- **Private app used by another organization**: an organization can never install a private app; the install is refused even with a direct link.
- **Account limit**: an owner who already has the maximum number of apps cannot register another.

## Requirements *(mandatory)*

### Functional Requirements

**Registration and keys**

- **FR-001**: Any user MUST be able to register apps under their own account, and organization owners MUST be able to register apps under the organization, up to a limit of 100 apps per owner.
- **FR-002**: The system MUST return an app's private key exactly once, when it is generated, and MUST allow at most two active keys per app at a time. Deleting a key MUST take effect immediately.
- **FR-003**: App slugs MUST be unique across the instance. Each app MUST have one bot account named `<slug>[bot]` that uses no seat and cannot sign in.

**Installations and credentials**

- **FR-004**: An app MUST be able to list its own installations and obtain credentials for them only by proving its identity with its private key. No other credential MUST be accepted for those operations.
- **FR-005**: Permissions of an issued credential MUST be computed at the time it is issued, from the app's current permissions and the installation's repository selection.
- **FR-006**: The app MUST be able to request a credential narrowed to some repositories in the selection and some of the computed permissions. Requests beyond these limits MUST be refused.
- **FR-007**: Credentials MUST expire one hour after issue. The lifetime MUST NOT be configurable above one hour.
- **FR-008**: Installation credentials MUST work on the REST API, Git over HTTP, Git LFS and the package registry, limited to the repositories and permissions defined by FR-005 and FR-006.
- **FR-009**: Suspending an installation or uninstalling it MUST stop acceptance of all its credentials immediately, including credentials that have not yet expired.
- **FR-010**: Revoking an installation credential MUST be possible by the app, and takes effect immediately.

**Acting for a user**

- **FR-011**: Users MUST authorize an app through an approval step that states what the app will do on their behalf, and the authorization MUST be revocable.
- **FR-012**: A user-authorized app MUST reach only the repositories that the user can read and that are covered by an installation of the app. On those repositories it MUST carry the permissions of that installation.
- **FR-013**: User-authorized access tokens MUST be valid for eight hours, and refresh credentials MUST be valid for 30 days, unless revoked earlier.
- **FR-014**: Content created by a user-authorized app (commits made through the API, issues, comments, releases, reviews) MUST show the user as author with a "via <app name>" badge.

**Events**

- **FR-015**: An app MUST subscribe to events once for all its installations. Supported events: push, create and delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository, and member.
- **FR-016**: Each event delivery MUST contain the same information as a repository webhook delivery, plus the identifier and account of the installation it belongs to. Deliveries MUST be signed with the app's webhook secret.
- **FR-017**: The owner MUST be able to see recent deliveries with their outcome and redeliver any of them from the app's settings.
- **FR-018**: Installation lifecycle changes (created, deleted, suspended, unsuspended, repository selection changed) MUST always be delivered to the app, regardless of its subscribed events.
- **FR-019**: An app MUST NOT receive events for repositories outside an installation's selection.

**Repositories, branch protection and checks**

- **FR-020**: For installations on an account, the app's bot account MUST be addable to branch-protection push, merge and bypass allowlists in that account's repositories, like any user.
- **FR-021**: Apps with "commit statuses and checks: write" MUST be able to post commit statuses and check runs, and these MUST be usable as required status checks.

**Manifests**

- **FR-022**: A developer MUST be able to submit an app definition (name, homepage, description, logo link, webhook settings, redirect link, callback links, visibility, default permissions and default events) from an external site while signed in, and see a confirmation page before anything is created.
- **FR-023**: Confirming a manifest MUST create the app, its first key and its bot account, and return a single-use code valid for 10 minutes. The code MUST be exchangeable for the app identifier, client credentials, webhook secret and private key.
- **FR-024**: A manifest field that cannot be used MUST be shown next to that field with the problem and, for the logo, the HTTP status, content type and first 2 KB of the response.
- **FR-025**: The logo MUST be downloaded when the confirmation page is prepared, following up to five redirects, time out after 10 seconds, be limited to 1 MB, be resized to 256×256 and stored on the instance. The same process MUST run when an owner changes the logo link later.

**Installations and access control**

- **FR-026**: Owners of an account MUST be able to install a public app on that account, and only the app's owner MUST be able to install a private app, and only on the owner's own account.
- **FR-027**: Owners of an installation's account MUST be the only users who can change its repository selection, suspend it, unsuspend it, or uninstall it.
- **FR-028**: Repository admins MUST be able to see the installations that cover their repository and to request an app from the owners of the account. Owners MUST receive a notification of each request.
- **FR-029**: App owners MUST be able to change an app's permissions, events, webhook settings, visibility and logo at any time. When permissions or events change, the owners of every installation MUST be notified in-app and by email, and changed items MUST be marked on the installation page.
- **FR-030**: Site administrators MUST be able to suspend an app across the whole instance, and lift that suspension, from site administration.

**Operations**

- **FR-031**: Every app and installation change, credential issue and key change MUST be recorded in the audit log with the changed fields, and for credential issue the installation, repository count and permissions.
- **FR-032**: The feature MUST be switchable on or off for the whole instance, and the instance MUST be able to prevent ordinary users from registering apps while still allowing organization owners to do so.

### Key Entities

- **App**: An integration registered on the instance. Has an owner (a user or an organization), a unique slug, name, description, homepage, logo, permissions, subscribed events, webhook settings, callback links, visibility, and a bot account.
- **App key**: A private key the app holds to prove its identity. Identified by a fingerprint, with up to two active per app.
- **Bot account**: The identity under which an app acts with installation credentials. Named after the app's slug, and not a person's account.
- **Installation**: An app installed on one account, with a repository selection (all repositories or selected repositories), a suspension state, and the user who installed it.
- **Installation credential**: A short-lived credential issued to an app for one installation, narrowed to a set of repositories and permissions, valid for one hour.
- **User authorization**: A user's approval of an app to act on their behalf, with its access and refresh credentials.
- **Manifest code**: A single-use code, valid for 10 minutes, that exchanges a manifest result for an app's credentials.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An organization owner can review an app's permissions and install it on selected repositories in under 3 minutes, without help from the instance administrator.
- **SC-002**: In testing, 100% of requests made with an installation credential are refused for repositories outside its selection and for permissions beyond its limits.
- **SC-003**: After an owner suspends an installation, 100% of further requests using its credentials are refused, with no delay after the suspension is confirmed.
- **SC-004**: A developer can go from a filled-in manifest on their own site to a running app with its key in under 2 minutes.
- **SC-005**: Every event delivery is signed, and 100% of deliveries are listed in the app's delivery history with an option to redeliver.
- **SC-006**: Organization owners can see every permission change to an app that affects their installations within 1 minute of the change being saved.
- **SC-007**: By June 2027, 30% of the design-partner machine users are replaced by installed apps.

## Assumptions

- **Scope for this release**: The feature covers all ten user stories and the requirements above, targeting the 1.29 release. The milestone plan in the PRD (data model and registration first, then installations, then events and manifests, then user authorization and the admin interface) is sequencing for planning, not part of this specification.
- **Suspension overrides "finish cleanly"**: The PRD says already-issued credentials stay valid until they expire (FR-7), so that a running job finishes, but it also says suspension cuts off access "at once" (G4) and that tokens "stop working for the account" (Section 7.7). This specification follows the stronger requirement: suspension and uninstall stop all credentials immediately (FR-009), because the on-call owner needs one action that stops a misbehaving bot. Jobs must be restarted after unsuspension. This choice should be confirmed by the product owner.
- **Public app directory counts**: Install counts are not shown publicly in 1.29. They are visible to site administrators only (decision for PRD open question 1).
- **Admin view of apps**: Site administrators manage apps on a separate page under site administration. No "Apps" filter is added to the user list in 1.29 (decision for PRD open question 2).
- **Check runs in 1.29**: Check runs ship in 1.29 as required-check-capable results. Check run annotations are deferred to 1.30 (decision for PRD open question 3).
- **Terminology**: The user interface calls the identity a "bot account" and the app itself an "app", matching the PRD's terms (decision for PRD open question 4).
- **Existing OAuth2 applications and personal access tokens are unchanged**: they keep working, and fine-grained personal access tokens are out of scope.
- **Federation and hosting of app code are out of scope**: apps run wherever their developers run them, and no marketplace, billing or app review is provided.
- **Logo handling**: Logos are downloaded and stored on the instance, so the feature also works on air-gapped instances. Links that redirect are followed, up to five redirects.
- **Admin controls**: Instance settings cover enabling the feature and whether ordinary users can register apps; the lifetimes of user credentials, the per-owner app limit and the logo size limit have the PRD's defaults and are not exposed as settings in this specification. The PRD's additional settings (installation credential lifetime, maximum apps per owner, logo size) are kept as instance settings in planning.
- **Notifications**: Permission-change and installation-request notifications use the existing in-app and email notification channels.
- **Audit**: Audit records use the existing audit log, with the action names listed in the PRD.
- **Design partners**: Halvard Logistics, Corvina Health, Tessaract Games and Ondine Energy are the first users; beta access for them starts with the installation milestone, behind the feature switch.
