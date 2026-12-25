# Feature Specification: Gitea Apps

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Gitea Apps — installable integrations with their own identity (draft v0.7). Replace machine users and long-lived personal tokens with registered apps that have their own bot identity, are installed by organization owners on chosen repositories, authenticate with short-lived credentials, can act on behalf of a signed-in user, receive one event stream, and can be created in one step from a manifest."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Install an app with owner-reviewed access (Priority: P1)

A developer (Priya) registers an app, *ReleaseDesk*, with the permissions and events it needs. An organization owner (Marcus) opens the app, sees in plain language what it can do ("Read and write releases", "Receive push events"), chooses all repositories or a selection, and installs it. The app gets its own bot account and nothing in the organization is reachable by the app until this install happens.

**Why this priority**: This is the core value: a first-class integration identity whose reach is decided by owners. Every other story depends on apps and installations existing.

**Independent Test**: Register an app under a user account, then as an owner of an organization install it on two selected repositories and verify the installation record, the bot account and the reviewed permission list. Delivers an identity and an approved scope even before any token is issued.

**Acceptance Scenarios**:

1. **Given** a signed-in user, **When** they register an app with name, homepage, description, webhook settings, callback URL, permissions, events, visibility and logo, **Then** the app and its bot account `<slug>[bot]` are created and the App ID and client credentials are shown.
2. **Given** a public app and an organization owner, **When** the owner picks the organization and sees the permission and event list, **Then** the installation is created only after they confirm a repository selection (all, or a chosen list), and they are redirected to the app's callback URL with the installation identifier.
3. **Given** a private app owned by Priya, **When** an owner of another organization tries to install it, **Then** installation is refused; Priya can install it only on her own account.
4. **Given** an organization member who is not an owner, **When** they try to install an app on the organization, **Then** it is refused.
5. **Given** a repository admin, **When** they open the repository's Apps settings, **Then** they see the installations covering the repository and can request an app, and the organization owners are notified.
6. **Given** the app owner changes the app's permissions between the moment an owner opens the install screen and the moment they confirm, **When** they confirm, **Then** the installation is not created with permissions the owner has not seen; the screen is refreshed to show the current ones.

---

### User Story 2 - The app authenticates and acts as its bot (Priority: P1)

ReleaseDesk proves its identity with its private key, lists its installations, and requests a short-lived installation token for one installation, optionally narrowed to some repositories and permissions. With that token it works on the REST API, Git over HTTP, LFS and package registry as `releasedesk[bot]`, restricted to what the installation allows.

**Why this priority**: Without credentials the app cannot do anything; short-lived credentials replace the non-expiring machine-user token that motivates the feature.

**Independent Test**: Generate a key, sign an app JWT, list installations, obtain an installation token, create an issue in a covered repository (author is the bot), and fail to touch a repository outside the selection.

**Acceptance Scenarios**:

1. **Given** an app with an active key, **When** it presents a JWT signed with that key naming the app, **Then** it can list only its own installations and request tokens only for them.
2. **Given** a JWT signed with the key of app A but naming app B, an expired or over-long-lived JWT, a JWT with a different signing algorithm, or a JWT signed with a deleted key, **When** presented, **Then** it is rejected.
3. **Given** an installation with *selected repositories*, **When** the app requests a token without narrowing, **Then** the token reaches exactly those repositories with the permissions the app holds at that moment.
4. **Given** a token request that names repositories outside the selection or permissions above what the installation grants, **When** submitted, **Then** it is refused rather than silently widened.
5. **Given** an installation token, **When** the app calls an API, Git-over-HTTP, LFS or package endpoint, **Then** access is allowed only within the token's repositories and permission categories; anything outside those categories (for example user settings, site administration, creating apps or tokens) is denied.
6. **Given** an installation token, **When** one hour has passed since issue, **Then** it stops working, and the app requests a new one.
7. **Given** an app owner who removes a permission, **When** the app requests its next token, **Then** the token lacks that permission; tokens issued earlier lose it no later than their expiry.
8. **Given** the app holds an installation token, **When** it revokes that token, **Then** the token stops working at once.
9. **Given** an app with two active keys, **When** it signs with either, **Then** both work; **When** one key is deleted, **Then** JWTs signed with it are rejected immediately.

---

### User Story 3 - Suspend or uninstall to cut off access at once (Priority: P1)

An on-call owner (Marcus, or an SRE) finds a misbehaving bot at 2 a.m. and presses one button on the installation page. The app immediately stops receiving events and cannot use any token for that account, including tokens issued before the suspend. Unsuspending restores access; uninstalling removes the installation. A site administrator can suspend an app across the whole instance.

**Why this priority**: Immediate containment is a stated goal (G4) and a precondition for owners trusting automation in production.

**Independent Test**: Issue a token, suspend the installation, and verify that the already-issued token is refused at once and that events stop; unsuspend and verify a new token works.

**Acceptance Scenarios**:

1. **Given** an active installation with an unexpired token in use, **When** an owner suspends it, **Then** the next request with that token is refused and no further events are delivered for the account.
2. **Given** a suspended installation, **When** the app requests a new token for it, **Then** the request is refused.
3. **Given** a suspended installation, **When** an owner unsuspends it, **Then** new tokens can be issued and events resume.
4. **Given** an installation, **When** an owner uninstalls it, **Then** all its tokens stop working immediately and the app receives an `installation.deleted` notification.
5. **Given** a site administrator, **When** they suspend an app from Site administration → Apps, **Then** every installation of that app stops working (tokens, user-to-server access, events) until it is unsuspended.
6. **Given** a user who is not an owner of the account, **When** they try to suspend, unsuspend or uninstall, **Then** it is refused.

---

### User Story 4 - Create an app from a manifest (Priority: P2)

A developer's website offers **Create on Gitea**. Signed in, the developer lands on a confirmation page showing the app exactly as it will be created, with any unusable field flagged next to it. Confirming creates the app and its first key and sends the developer back to their site with a one-time code, which the site exchanges for the App ID, client credentials, webhook secret and private key.

**Why this priority**: Removes the afternoon of manual registration per bot (G6), but apps can be registered by hand without it.

**Independent Test**: Post a manifest from an external page, confirm, then exchange the code once; a second exchange and an exchange after ten minutes both fail.

**Acceptance Scenarios**:

1. **Given** a signed-in developer and a valid manifest, **When** it is submitted, **Then** a confirmation page shows the name, URLs, permissions, events and visibility as they will be created, and nothing is created until they confirm.
2. **Given** confirmation, **When** the app is created, **Then** the developer is redirected to `redirect_url` with a single-use code valid for 10 minutes that returns the App ID, client credentials, webhook secret and private key.
3. **Given** a used or expired code, **When** exchanged, **Then** it fails and no secret material is returned.
4. **Given** a `logo_url` that redirects up to five times to an image, **When** the confirmation page is prepared, **Then** the image is fetched, resized to 256×256 and stored with the app, so the app never links to the third-party host afterwards.
5. **Given** a field that cannot be used (for example a logo that returns HTTP 404, is not an image, is over the size limit, times out after 10 seconds, redirects more than five times, or points at a host the instance does not permit), **When** the confirmation page is shown, **Then** the problem appears next to that field with what was received: for the logo, the HTTP status, content type and the first 2 KB of the response (shown as plain text).
6. **Given** a logo hosted on an internal artifact server, **When** the instance administrator has allowed that host for outbound requests, **Then** it works like any other logo; **When** the host is not allowed, **Then** the field shows that the host is blocked by instance policy and no request is made to it.
7. **Given** the app owner later changes the logo URL in app settings, **Then** the same fetch, limits, host rules and error display apply.
8. **Given** a manifest submitted from another site, **When** the developer confirms, **Then** creation requires an action on the Gitea confirmation page itself and creates exactly what was displayed.

---

### User Story 5 - Act on behalf of a signed-in user (Priority: P2)

Lena signs in to ReleaseDesk with Gitea and approves "ReleaseDesk wants to act on your behalf". ReleaseDesk receives a token that acts as Lena, only on repositories that are both covered by an installation of the app and visible to Lena, and never with more rights than Lena herself has there. A release it creates shows Lena as author with a "via ReleaseDesk" badge.

**Why this priority**: Required for apps with their own web UI (Halvard's release portal), but not for bot-style integrations.

**Independent Test**: Authorize as a user with read-only access to one repository and write access to another, both covered by an installation granting release write; verify release creation succeeds only on the second and shows the badge.

**Acceptance Scenarios**:

1. **Given** an app with client credentials and a callback URL, **When** a user completes the authorization flow, **Then** the app receives a token valid 8 hours with a refresh token valid 30 days, and refresh and revocation behave as for other authorized applications.
2. **Given** a repository not covered by any installation of the app, or not visible to the user, **When** the app uses the user's token on it, **Then** access is denied.
3. **Given** a covered repository where the user has only read access, **When** the app tries to write, **Then** it is denied; effective rights are the lesser of the user's rights and the installation's permissions.
4. **Given** the user loses access to a repository (removed from team) or the installation is suspended or uninstalled, **When** the token is used afterwards, **Then** access is gone immediately, without waiting for token expiry.
5. **Given** content created through a user token (commits made through the API, issues, comments, releases, reviews), **When** viewed, **Then** it shows the user as author and a "via <app>" badge that cannot be set or forged by the caller.
6. **Given** a user who revokes the app's authorization, **When** the app uses the token, **Then** it is refused.

---

### User Story 6 - Receive one event stream for all installations (Priority: P2)

An app subscribes once to events and receives signed deliveries for every installation that covers the event's repository. Payloads match repository webhooks plus an `installation` object. The app owner can review recent deliveries and redeliver. Installation lifecycle events always arrive.

**Why this priority**: Event-driven bots and chat-ops need it, but token-based polling works without it.

**Independent Test**: Install on two accounts, push to a covered and an uncovered repository, and verify exactly one signed delivery for the covered one; verify the delivery in the list and redeliver it.

**Acceptance Scenarios**:

1. **Given** an installation with *selected repositories*, **When** an event occurs in a repository outside the selection, **Then** nothing is delivered.
2. **Given** a suspended installation or an app suspended instance-wide, **When** an event occurs, **Then** nothing is delivered (except the lifecycle notice of the suspension itself).
3. **Given** an app that subscribes to an event whose underlying permission it does not hold (for example issue events without issue read), **When** the event occurs, **Then** it is not delivered.
4. **Given** a delivery, **When** received, **Then** it carries an HMAC-SHA256 signature made with the app's webhook secret and an `installation` object with the installation's id and account.
5. **Given** the app owner opens Recent deliveries, **When** they redeliver one, **Then** it is sent again and recorded; redelivery for an installation that is now suspended or removed is refused.
6. **Given** installation created, deleted, suspended, or repositories added or removed, **Then** the app is notified regardless of its event subscriptions, provided its webhook is active.
7. **Given** a webhook URL pointing at a host that outbound-request policy forbids, **Then** deliveries are not made and the failure is visible in the delivery list.

---

### User Story 7 - Evolve an app with owner consent (Priority: P3)

App owners change permissions, events, webhook settings and visibility as the integration grows. Installation owners are told what changed. Narrowing takes effect right away; **widening** (new permissions, higher access levels) does not take effect for an installation until its owners approve.

**Why this priority**: Keeps G2 true over time; needed for a safe long-lived ecosystem but not for first use.

**Independent Test**: Add a permission to an installed app and verify the installation owner is notified, the line is marked **Updated**, tokens don't carry the new permission until approved, and approval enables it.

**Acceptance Scenarios**:

1. **Given** an app owner who adds a permission or raises one from read to write, **When** saved, **Then** owners of every installation receive an in-app and email notification listing the change, and the installation page marks it **Updated**; the installation keeps its previously approved permissions until an owner approves.
2. **Given** an app owner who removes a permission or event, **When** saved, **Then** it applies from the next token issue, with older tokens carrying it no longer than their remaining lifetime.
3. **Given** an app owner who adds an event subscription, **Then** the same notification applies, and events are not delivered for it until approved (or while the app holds no matching permission).
4. **Given** a public app switched to private, **Then** existing installations keep working and new installations on other accounts are refused.

---

### User Story 8 - Allow bots to merge and push on protected branches (Priority: P3)

A repository admin adds an app's bot account to the push, merge or bypass allowlists of a branch protection rule so release and merge bots can do their job. The app can post commit statuses that can be required checks.

**Why this priority**: Needed to run release and merge bots on protected branches, but depends on stories 1–2.

**Independent Test**: Allowlist a bot for merging, merge a pull request with its token, and block the merge via a required status that the bot's token posts.

**Acceptance Scenarios**:

1. **Given** an app installed on the repository's owner, **When** a repository admin searches for users to add to a branch-protection allowlist, **Then** the app's bot is selectable; bots of apps not installed on that owner are not.
2. **Given** an allowlisted bot, **When** its installation token acts, **Then** the allowlist grants only what the token's own permissions allow.
3. **Given** an app with commit status write permission, **When** it posts a status to a covered repository, **Then** the status is recorded under its bot identity and can be required by branch protection.
4. **Given** an app without that permission, **When** it posts a status, **Then** it is denied.

---

### User Story 9 - Administer and observe apps (Priority: P3)

A site administrator configures whether apps are enabled, whether ordinary users can register apps, token lifetimes, per-owner app limit and logo size limit. They see all apps on one Site administration page and can suspend any of them. Security-relevant actions are recorded.

**Why this priority**: Operational control and traceability; the feature is usable by defaults without it.

**Independent Test**: Toggle each setting and verify the behavior; check that each lifecycle action produces an audit entry without secrets.

**Acceptance Scenarios**:

1. **Given** apps are disabled, **Then** all app screens and endpoints are unavailable, app credentials are refused, and stored data is preserved for re-enabling.
2. **Given** user app registration is disabled, **Then** ordinary users cannot register apps, existing user apps keep working, and organization owners can still register organization apps.
3. **Given** an owner already has the configured maximum number of apps, **When** they register another, **Then** it is refused with a clear message.
4. **Given** an installation token lifetime configured above one hour, **Then** the effective lifetime is one hour and a warning is logged at startup.
5. **Given** app, key, installation, repository-selection and token-issue actions, **Then** each is recorded in the audit log with actor, target and (for updates) changed fields, and never with private keys, secrets or token values.
6. **Given** the administrator opens Site administration → Apps, **Then** they see every app with owner, visibility, installation count and suspension state; install counts are not shown in the public App directory.

---

### Edge Cases

- An app is deleted: its bot account, keys, tokens, installations and user authorizations are removed; installation owners are notified and the app receives no further deliveries.
- An organization or user account that owns an app or has installations is deleted: owned apps are deleted; installations on that account are removed.
- A repository in an installation is deleted, renamed or transferred out of the installation's account: the app loses access to it; for renames the installation follows the repository.
- A repository is added to the account while the installation is *All repositories*: it is covered immediately, including for events.
- A repository is removed from a *selected* installation: tokens issued earlier lose access to it at once.
- The app owner exceeds the maximum number of keys: refused until one is deleted. Deleting the last key leaves the app unable to authenticate until a new key is generated.
- Two apps request the same slug, or the slug is changed to an existing one: refused. Slug rules are those of usernames with the `[bot]` suffix always appended; a slug can never collide with a regular username because regular usernames cannot contain brackets.
- A manifest has missing or malformed fields, an unknown permission or event, a non-http(s) redirect or logo URL, or a callback URL that is not a valid URL: each is reported next to the field and the app cannot be created until fixed.
- A manifest submitted while signed out: the developer is asked to sign in and then returned to the confirmation page without losing the manifest.
- The manifest code is guessed or replayed: single use, 10 minutes, unguessable; after use or expiry the stored secret material (private key, webhook secret) is no longer retrievable.
- Clock skew: a JWT whose issue time is up to 60 seconds in the future is accepted; more than that is rejected.
- A bot account attempts to sign in with a password, web session or SSH: refused; bot accounts cannot sign in.
- An installation covers a repository where an app's bot has been allowlisted, then the installation is suspended: the allowlist entry stays but grants nothing.
- Apps that are installed on a user account (rather than an organization) behave the same except that organization-member permission does not apply.
- Existing OAuth2 applications and personal tokens are unaffected.

## Requirements *(mandatory)*

### Functional Requirements

**Registration, identity and keys**

- **FR-001**: Any user MUST be able to register apps under their account (unless user registration is disabled by the administrator), and organization owners MUST be able to register apps under their organization. Each owner is limited to a configurable number of apps (default 100).
- **FR-002**: Each app MUST have a name, slug, homepage, description, logo, permissions, subscribed events, webhook URL, secret and active flag, one or more callback URLs, and a visibility of private or public.
- **FR-003**: App slugs MUST be unique across the instance. Each app MUST get a bot account named `<slug>[bot]` that appears as author of everything the app does with installation tokens, cannot sign in by any method, and does not count as a regular user.
- **FR-004**: Permissions MUST be set per category as none, read or write: metadata (always read), contents, issues, pull requests, commit statuses, releases, packages, and organization members (read only, account-level). Repository permissions apply per repository.
- **FR-005**: App owners MUST be able to generate keys; the private key MUST be shown once as a downloadable PEM file and never again, while Gitea retains only the public key and its fingerprint (shown in app settings). At most two active keys per app; deleting a key MUST take effect immediately.
- **FR-006**: After registration the App ID and client credentials MUST be shown to the app owner; client secrets MUST be stored so they cannot be read back after creation.
- **FR-007**: Only the app owner (the user, or owners of the owning organization) MUST be able to edit an app, manage its keys, and view its deliveries; deleting an app MUST remove all associated access.

**Installation**

- **FR-008**: Organization owners MUST be able to install a public app on organizations they own, and any user on their own account. Private apps MUST be installable only on the app owner's own account.
- **FR-009**: The install screen MUST list permissions and events in plain language and require the installer to choose *All repositories* (including repositories created later) or *Selected repositories* before anything is granted. The installation MUST be created only with the permissions and events displayed on that screen.
- **FR-010**: On installation, the installer MUST be redirected to the app's primary callback URL with the installation identifier.
- **FR-011**: Owners of the account MUST be able to change the repository selection, suspend, unsuspend and uninstall; no one else may. Site administrators MUST be able to suspend and unsuspend an app instance-wide.
- **FR-012**: Repository admins MUST see which installations cover their repository and be able to request an app, which notifies the account's owners.
- **FR-013**: An App directory MUST list public apps with their description and requested access.

**App JWT and installation tokens**

- **FR-014**: The app-level endpoints MUST accept only an app JWT, signed with RS256 by an active key belonging to the app named in the JWT's issuer claim, with a lifetime of at most 10 minutes and 60 seconds of permitted clock skew. All other algorithms and keys not belonging to the named app MUST be rejected.
- **FR-015**: An app MUST be able to read its own details, list its installations and read one installation, and only its own.
- **FR-016**: The app MUST be able to request an installation token for one of its active (not suspended) installations. Permissions and repositories are computed when the token is issued from the app's approved permissions and the installation's selection. The request MAY narrow repositories (within the selection) and permissions (within those computed); asking for more MUST be refused.
- **FR-017**: Installation tokens MUST expire one hour after issue (configurable only downward), be shown once at issue, be stored so they cannot be recovered, and be revocable by the holder at any time.
- **FR-018**: Suspending or uninstalling an installation, suspending the app, or deleting a key's app MUST invalidate that installation's already-issued tokens at once, so G4 holds. (This supersedes the idea that in-flight jobs run to completion.)
- **FR-019**: Installation tokens MUST work for the API, Git over HTTP, LFS and package registry, limited to the token's repositories and permission categories. Operations outside the permission categories (account settings, site administration, managing apps or tokens, repository deletion and similar) MUST be denied. Installation tokens MUST NOT be able to issue further tokens.
- **FR-020**: An app MUST be able to list the repositories its current installation token can access.

**Acting for a user**

- **FR-021**: Users MUST be able to authorize an app through the standard authorization-code flow using the app's client credentials and registered callback URLs (exact match). Resulting tokens last 8 hours (configurable) with refresh tokens lasting 30 days; refresh and revocation work like existing authorized applications.
- **FR-022**: A user token MUST reach only repositories that are both covered by an active installation of the app and visible to the user, and its effective rights on them MUST be the lesser of the user's rights and the installation's approved permissions. This MUST be evaluated at request time, so loss of user access or suspension takes effect immediately.
- **FR-023**: Content created with a user token (commits through the API, issues, comments, releases, reviews) MUST show the user as author with a "via <app>" badge set by the system.

**Events**

- **FR-024**: Apps MUST subscribe once for all installations to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository, member. (Check run events follow with check runs; see Assumptions.)
- **FR-025**: An event MUST be delivered to an app only for installations that are active, whose app is not suspended, that cover the event's repository, and for which the app holds read access to the event's content category.
- **FR-026**: Payloads MUST match repository webhook payloads plus an `installation` object with id and account, MUST be signed with HMAC-SHA256 using the app's webhook secret in the `X-Gitea-Signature` header, and MUST follow the instance's existing outbound-request restrictions and retry behavior.
- **FR-027**: App owners MUST see recent deliveries with outcome and be able to redeliver them.
- **FR-028**: Installation created, deleted, suspended, unsuspended, and repositories added or removed MUST always be delivered, independent of subscriptions.

**Changes to apps**

- **FR-029**: When an app's permissions or events change, owners of every installation MUST be notified in-app and by email with the changes listed, and the installation page MUST mark them **Updated**.
- **FR-030**: Widening changes (new permission, higher access level, new event) MUST NOT apply to an existing installation until an owner of its account approves them; narrowing changes apply immediately to new tokens.

**Manifests**

- **FR-031**: A signed-in user MUST be able to submit a manifest from an external site to a user or organization endpoint and see a confirmation page; creation MUST require a deliberate confirmation on Gitea and create exactly what was shown.
- **FR-032**: A manifest accepts name, url, description, logo_url, hook_attributes (url, active), redirect_url, callback_urls, public, default_permissions and default_events. Each unusable field MUST be flagged next to the field with what was received.
- **FR-033**: A logo URL MUST be fetched on the server, following at most five redirects, with a 10-second timeout and a size limit (default 1 MB), resized to 256×256 and stored locally. Every request, including each redirect hop, MUST obey the instance's existing outbound host restrictions. For failures the page MUST show HTTP status, content type and the first 2 KB of the response as plain text, and MUST NOT show a response excerpt for a host that was blocked.
- **FR-034**: Confirming MUST create the app and its first key and redirect to `redirect_url` with a single-use code valid 10 minutes, exchangeable without signing in for the App ID, client credentials, webhook secret and private key. Used or expired codes MUST return nothing.

**Branch protection and statuses**

- **FR-035**: Bot accounts of apps installed on the repository's owner MUST be selectable in branch-protection push, merge and bypass allowlists. Allowlisting never grants more than the token's own permissions.
- **FR-036**: Apps with commit statuses write permission MUST be able to post statuses that can be required checks.

**Administration, configuration and audit**

- **FR-037**: Instance configuration MUST offer: apps enabled (default on), ordinary users may register apps (default on), installation token lifetime (default and maximum 1 hour), user token lifetime (default 8 hours), maximum apps per owner (default 100) and logo maximum size (default 1 MB). When apps are disabled, all app screens, endpoints and credentials are refused, and data is retained.
- **FR-038**: Site administrators MUST have one Site administration → Apps page listing all apps with owner, visibility, installation count and suspension state, with suspend and unsuspend actions.
- **FR-039**: Creating, updating (with changed fields), deleting apps; creating and deleting keys; creating, deleting, suspending and unsuspending installations; changing repository selection; and issuing installation tokens (installation, repository count, permissions) MUST be recorded in the audit log, without secrets.
- **FR-040**: The management actions above (apps, installations, selection, suspension) MUST also be available through the public API with the same permission rules, and API documentation MUST cover all new endpoints.

### Key Entities

- **App**: An integration registered by a user or organization. Identity, description, logo, approved access (permissions, events), webhook settings, callback URLs, visibility, suspension state, a bot account, an OAuth client identity.
- **Bot account**: The app's own user identity, `<slug>[bot]`; cannot sign in.
- **App key**: A public key with fingerprint; at most two active; the private half exists only with the developer.
- **Installation**: An app on one account, with repository selection, approved permissions and events, who installed it, and suspension state.
- **Installation repository**: A repository in a *selected* installation.
- **Installation token**: Short-lived credential for one installation with a fixed repository list and permission set.
- **User authorization**: A user's grant to an app for acting on their behalf.
- **Manifest code**: One-time, 10-minute handle for collecting the results of a manifest creation.
- **App delivery**: A recorded event delivery to an app, redeliverable by the app owner.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can create a fully configured app from a manifest in under 2 minutes and one confirmation click, versus the current manual registration of several minutes per app.
- **SC-002**: After an owner suspends or uninstalls an app, 100% of requests with that app's credentials for the account are refused within 5 seconds, including with tokens issued before.
- **SC-003**: No credential an app uses on API, Git, LFS or package requests is valid for longer than 1 hour (bot) or 8 hours (user-delegated).
- **SC-004**: In authorization tests, 0 cases allow an app to read or write a repository outside its installation's selection, or a user-delegated token to exceed the user's own rights.
- **SC-005**: An owner can find an app, review all requested access and complete an installation on selected repositories in under 3 minutes, and 90% of design-partner owners report they can state what the app can do afterward.
- **SC-006**: An on-call owner can suspend a misbehaving app within 30 seconds of opening the installation page.
- **SC-007**: A manifest with an unusable field is fixed by the developer from the confirmation page alone, with no support request, in at least 90% of cases in design-partner trials.
- **SC-008**: Within 5 months of release, at least 30% of design-partner machine users are deactivated after a matching app is installed (business outcome, measured with partners, not by the product).
- **SC-009**: Existing OAuth2 applications, personal tokens and repository webhooks behave unchanged: all existing tests continue to pass.

## Assumptions

- **Suspension beats in-flight jobs**: The PRD's goal of instant cut-off conflicts with letting issued tokens live out their hour. Instant cut-off wins; tokens are checked against the installation state on every use.
- **Owner consent for widening**: The PRD only notifies owners of permission changes. To keep "owners decide what an app can reach", widening requires approval, narrowing does not.
- **User tokens are capped by the user**: The PRD gives user tokens the installation's permissions. This is limited to the lesser of the user's rights and the installation's, so an app can never raise a user's privileges.
- **Key must belong to the named app**: A JWT is valid only if its signing key belongs to the app in its issuer claim.
- **Event delivery honors selection and permissions**: Events go only for repositories covered by the installation and categories the app can read, beyond what the PRD's owner-wide query states.
- **Logo fetch obeys existing outbound host policy**: The logo download follows the instance's existing webhook host allow-list on every hop. Internal artifact servers work once an administrator allows them; this is the answer to "must work the same way" without opening internal-network access to every user. Response excerpts are shown only for permitted hosts.
- **Open question 1 (install counts)**: Visible only to site administrators.
- **Open question 2 (admin user list filter)**: A separate Site administration → Apps page only.
- **Open question 3 (check runs)**: Gitea has no native check-run concept today, so check runs and the check-run event follow in 1.30 together with annotations. Release 1.29 ships commit statuses. The permission category is named "commit statuses and checks" so it will cover both.
- **Open question 4 (naming)**: "Bot account" is used in the UI.
- **Callback URLs**: Apps may register several; installation redirects go to the first one (primary). Matching in the authorization flow is exact.
- **Disabled/beta**: The PRD sets apps enabled by default while also describing a design-partner beta. The configuration default stays enabled as specified; beta access is through pre-release builds from the installation milestone onward.
- **Visibility change**: Changing public to private keeps existing installations and blocks new ones elsewhere.
- **Commit badge**: Git commit contents are not altered; the "via" badge is attached to the records Gitea keeps and shows (issues, comments, releases, reviews, activity entries).
- **Metrics**: Product metrics listed in the PRD (apps registered, active installations, tokens per hour, delivery success rate) are available to administrators; the machine-user retirement metric is measured with design partners.
- **Out of scope**: Marketplace and billing, federation, hosting app code, replacing OAuth2 applications, fine-grained personal tokens, Actions-based apps, check-run objects and annotations.
- **Dependencies**: Reuses the existing authorization-code flow, webhook delivery and retry, avatar storage, notification, email, audit and branch-protection facilities.
