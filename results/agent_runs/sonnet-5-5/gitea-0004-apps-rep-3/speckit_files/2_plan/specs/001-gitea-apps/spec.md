# Feature Specification: Gitea Apps

**Feature Branch**: `001-gitea-apps` (no branch created; the spec directory is independent of the git branch)

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Gitea Apps — installable integrations with their own identity. Replace machine users with registered apps that organizations install after reviewing permissions, that authenticate with a private key and short-lived installation tokens, act as their own bot account or on behalf of a signed-in user, receive one webhook stream, and can be created in one step from a manifest."

## Overview

Teams automate Gitea with "machine users" holding long-lived, broad personal access tokens. Gitea Apps give an integration its own identity: it is registered once, installed by an account owner who reviews what it may reach, authenticates with short-lived credentials, acts as a bot account (`<slug>[bot]`) or on behalf of a user, and receives one event stream for all installations. Existing OAuth2 applications keep working and are not replaced.

Personas: **Priya** (app developer), **Marcus** (organization owner), **Repository admins**, **Lena** (organization member using an app), **Aditya** (site administrator).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Install an app with owner-approved reach and let it act as a bot (Priority: P1)

Priya registers *ReleaseDesk* (name, homepage, description, logo, permissions, events, webhook, callback URL, visibility), receives its App ID and client credentials, and generates an app key (private key downloaded once). Marcus opens the app, picks the `halvard` organization, reviews permissions and events in plain language, chooses all repositories or a selection, and installs. ReleaseDesk proves its identity with a short-lived signed assertion, obtains a one-hour installation token, and acts as `releasedesk[bot]` only on the repositories and with the permissions the installation allows.

**Why this priority**: This is the core replacement for machine users (goals G1–G3, G5). Without it nothing else has value.

**Independent Test**: Register an app, generate a key, install it on an organization with two selected repositories, obtain an installation token, create an issue on a selected repository (succeeds, authored by the bot), and attempt the same on an unselected repository (denied).

**Acceptance Scenarios**:

1. **Given** a user with no apps, **When** they register an app and generate a key, **Then** the app and its bot account exist, the App ID and client credentials are shown, and the private key is displayed once and never retrievable again.
2. **Given** an installed app and a valid signed assertion, **When** the app lists its installations and requests an installation token, **Then** it receives a token that expires one hour after issue.
3. **Given** an installation limited to repositories A and B with `issues: write` and `contents: read`, **When** the app uses its token, **Then** it can create issues on A and B, can read but not push contents, and gets no access to repository C; issues it creates are authored by the bot account.
4. **Given** an app that does not hold the permission, **When** a token request asks for more permissions or for repositories outside the selection, **Then** the request is rejected rather than silently trimmed.
5. **Given** an installation token, **When** it is used for Git over HTTP, LFS and package registry requests, **Then** the same repository and permission limits apply as for the REST API.
6. **Given** a private app owned by Priya, **When** Marcus tries to install it on `halvard`, **Then** it is not offered; Priya can install it on her own account.
7. **Given** an app whose assertion is signed with a deleted key, **When** it calls the app endpoints, **Then** it is rejected immediately.

---

### User Story 2 - Suspend, uninstall and narrow access instantly (Priority: P1)

Marcus (or Aditya for the whole instance) stops a misbehaving app with one action. Access ends at once, including tokens already issued.

**Why this priority**: Goal G4 and a design-partner requirement (Ondine); it is the safety net that makes broad adoption acceptable.

**Independent Test**: Issue a token, suspend the installation, and confirm the same token is rejected on the next request; unsuspend and confirm a new token works.

**Acceptance Scenarios**:

1. **Given** a valid installation token, **When** an owner suspends the installation, **Then** that token and all other tokens for the installation are rejected on the next request, no events are delivered for the account, and new token requests are refused.
2. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app can request new tokens and receives events again (earlier tokens stay dead).
3. **Given** an installation, **When** an owner uninstalls it, **Then** its tokens stop working, it disappears from the account, and the app is notified by a lifecycle event.
4. **Given** an installation on selected repositories, **When** an owner removes a repository from the selection, **Then** existing tokens lose access to that repository at once.
5. **Given** an app installed on several organizations, **When** a site administrator suspends the app instance-wide, **Then** all its installation tokens and user tokens stop working everywhere until unsuspended.

---

### User Story 3 - Receive one event stream for all installations (Priority: P2)

The app subscribes to events once. Each event on a repository covered by an installation is delivered, signed, with an `installation` reference. The app owner sees recent deliveries and can redeliver.

**Why this priority**: Needed by most real integrations (release tooling, dependency bots, chat-ops) but a token-only app is already useful.

**Independent Test**: Subscribe an app to push events, install it on one of two repositories, push to both, and confirm one signed delivery arrives for the covered repository only.

**Acceptance Scenarios**:

1. **Given** an app subscribed to push events with an active installation covering repository A, **When** someone pushes to A, **Then** one delivery arrives with a repository-webhook-shaped payload plus the installation's id and account, signed with the app's webhook secret.
2. **Given** the same installation does not cover repository C, **When** someone pushes to C, **Then** nothing is delivered for C.
3. **Given** a suspended installation, an instance-suspended app, or an app lacking the permission matching the event, **When** the event fires, **Then** nothing is delivered.
4. **Given** installation created, deleted, suspended or repositories added/removed, **When** it happens, **Then** the app receives the lifecycle event even if it did not subscribe to it.
5. **Given** failed deliveries, **When** the app owner opens Recent deliveries, **Then** they see each attempt with status and can redeliver; redelivery for a suspended or removed installation is refused.

---

### User Story 4 - Create an app from a manifest in one step (Priority: P2)

Priya's website posts a manifest. Gitea shows a confirmation page with the app as it will be created, flags unusable fields with what was received, and after confirmation creates the app, generates its first key, and redirects back with a single-use code that the website exchanges for the credentials.

**Why this priority**: Goal G6; high value for teams shipping many bots, but registration by form already works.

**Independent Test**: Post a manifest with a redirecting logo URL; confirm the page, create the app, exchange the code once (works), and again (fails).

**Acceptance Scenarios**:

1. **Given** a signed-in user and a valid manifest, **When** the website posts it, **Then** a confirmation page shows the complete app and creates nothing until the user clicks **Create app**.
2. **Given** confirmation, **When** the app is created, **Then** the browser returns to the manifest's redirect URL with a code; exchanging it within 10 minutes returns App ID, client credentials, webhook secret and private key; a second exchange, or one after 10 minutes, fails.
3. **Given** a logo URL that redirects (up to five hops), **When** the confirmation page is prepared, **Then** the image is fetched, converted to a 256×256 logo stored on the instance, and the app never links to the third-party host afterwards.
4. **Given** a logo that cannot be used (error status, wrong content type, too large, too many redirects, timeout, host not permitted), **When** the page renders, **Then** the problem appears next to the logo field with the HTTP status, content type and, for permitted hosts and text content, the first 2 KB of the response; the user may still create the app without a logo.
5. **Given** another unusable field (unknown permission or event, malformed URL, taken name), **When** the page renders, **Then** the problem is shown next to the field with the received value, and creation is blocked until the manifest is fixed.
6. **Given** a manifest posted to the organization route, **When** the user is not an owner of that organization, **Then** the request is refused.

---

### User Story 5 - Act on behalf of a signed-in user (Priority: P2)

Lena signs in to ReleaseDesk with Gitea, approves it once, and ReleaseDesk acts as her. A release it creates shows Lena as author with a "via ReleaseDesk" badge. It can never do more than Lena herself may do.

**Why this priority**: Goal-adjacent (design partner Halvard), important for apps with their own UI, but depends on stories 1 and 2.

**Independent Test**: Lena authorizes the app, the app lists her visible repositories, creates a release on a repository where she has write access (succeeds, badge shown) and tries one where she only has read (denied).

**Acceptance Scenarios**:

1. **Given** an app with a callback URL, **When** a user completes the sign-in flow, **Then** the app receives a token valid eight hours and a refresh token valid 30 days.
2. **Given** Lena has read access to repository X and write access to Y, and the installation grants `contents: write` on both, **When** the app acts with Lena's token, **Then** it can write to Y and only read X.
3. **Given** a repository not covered by any installation of the app, **When** the app acts with Lena's token, **Then** it has no access to it even if Lena does.
4. **Given** content created with a user token (API commits, issues, comments, releases, reviews), **When** it is displayed, **Then** it shows the user as author with a "via <app>" badge.
5. **Given** Lena is removed from the organization, her access is reduced, or the installation is suspended, **When** the app next acts, **Then** the change takes effect immediately.
6. **Given** a user, **When** they open their authorized apps and revoke one, **Then** that app's user tokens stop working.

---

### User Story 6 - Keep installed apps under owner control as the app evolves (Priority: P2)

App owners change permissions, events and visibility over time. Installation owners are told what changed and approve any expansion before it takes effect. Repository admins see which apps cover their repository and can request one.

**Why this priority**: Preserves goal G2 over an app's lifetime and enables Corvina's "see exactly what it can do" requirement.

**Independent Test**: Raise an app's permission from `issues: read` to `write`; confirm the installation keeps `read` and shows an **Updated** pending line until the owner approves.

**Acceptance Scenarios**:

1. **Given** an installed app, **When** its owner adds a permission or raises one to a higher level, or adds an event, **Then** installation owners are notified (in-app, and by email when email is configured) with the list of changes, the installation page marks the lines **Updated**, and the installation keeps operating on the previously approved permissions and events until an owner approves.
2. **Given** an app lowers or removes permissions or events, **When** the change is saved, **Then** new tokens reflect it at once; tokens issued earlier carry the old permissions for at most one hour.
3. **Given** a repository admin, **When** they open the repository's Apps tab, **Then** they see installations covering the repository and can request an installable app, which notifies the account owners.
4. **Given** the App directory, **When** any signed-in user browses it, **Then** only public apps appear.

---

### User Story 7 - Let bots do their job on protected branches and checks (Priority: P3)

Repository admins add an app's bot to push, merge and bypass allowlists. Apps with `commit statuses and checks: write` post commit statuses that can be required.

**Why this priority**: Release and merge bots need it, but it extends already-working behavior.

**Independent Test**: Add the bot to a branch's push allowlist; push with a `contents: write` token succeeds, and with a `contents: read` token fails.

**Acceptance Scenarios**:

1. **Given** an app installed on the repository's owner and covering the repository, **When** a repository admin adds its bot to a protection allowlist, **Then** the entry is accepted; bots of apps not installed on that owner are not offered.
2. **Given** an allowlisted bot whose installation is suspended or removed, **When** it tries to push or merge, **Then** it is denied.
3. **Given** an app with `commit statuses and checks: write`, **When** it posts a status, **Then** it appears on the commit and can satisfy a required status check.

---

### User Story 8 - Instance control and visibility (Priority: P3)

Aditya enables or disables Apps, controls whether ordinary users may register apps, tunes limits, and manages apps from a site administration page. Every security-relevant app action is audited.

**Why this priority**: Operational necessity but not on the critical user path.

**Independent Test**: Set the user-registration switch off; an ordinary user cannot register an app, while an organization owner still can.

**Acceptance Scenarios**:

1. **Given** Apps disabled, **When** any app feature is requested, **Then** the app endpoints and pages are unavailable, installation and user tokens are rejected, and stored data is retained.
2. **Given** user registration of apps switched off, **When** an ordinary user tries to register under their account, **Then** it is refused; organization owners and site administrators can still register.
3. **Given** an owner already at the per-owner app limit, **When** they register another, **Then** it is refused with a clear message.
4. **Given** the actions listed in FR-032, **When** they occur, **Then** each is recorded in the audit log with actor, target and relevant details.

### Edge Cases

- **Key theft across apps**: A signed assertion whose key belongs to a different app than the one named as issuer is rejected.
- **Weak assertions**: Assertions using any algorithm other than RS256, lacking an expiry, expiring more than 10 minutes after issue, or outside the 60-second clock tolerance are rejected.
- **Repository lifecycle**: Repositories created later are covered by "all repositories" installations; deleted or transferred-away repositories leave the selection and token access; "selected" installations never gain repositories automatically.
- **Account deletion**: Deleting an organization or user removes its installations; deleting an app owner deletes its apps. Deleting an app uninstalls it everywhere, revokes all tokens, removes keys, keeps the bot account (deactivated) so past authorship remains, and keeps the slug reserved so nobody can later impersonate the old bot.
- **Person leaves**: Installations and bot activity do not depend on the person who installed the app; removing that person changes nothing.
- **Manifest code never exchanged**: After 10 minutes the code and the held private key are discarded; the owner generates a new key in settings.
- **Manifest and URL safety**: Logo fetches follow the instance's existing outbound-request host policy on every redirect hop, so internal artifact servers work only where an administrator has allowed them; echoed manifest values are shown as plain text; homepage, webhook, callback and redirect URLs must be http or https.
- **Third key**: Creating a third active key is refused until one is deleted.
- **Token limits**: Configured token lifetime above one hour is capped at one hour.
- **Slug conflicts**: Slugs colliding with an existing slug (case-insensitively), a reserved name, or a previously used slug are refused.
- **Flood protection**: A repeated invalid-assertion or invalid-code attempt does not reveal whether an app or key exists.
- **Large selections**: Installations on organizations with thousands of repositories remain usable.

## Requirements *(mandatory)*

### Functional Requirements

**Registration, keys, identity**

- **FR-001**: Users MUST be able to register apps under their account, and organization owners under their organization. The per-owner limit MUST default to 100 and be configurable.
- **FR-002**: Registering an app MUST create its bot account named `<slug>[bot]`, which cannot sign in and does not count against any user seat or user limit. App slugs MUST be unique across the instance and the slug MUST NOT change after creation.
- **FR-003**: Apps MUST have name, description, homepage, logo, permissions, subscribed events, webhook URL/secret/active flag, callback URLs and visibility (private: installable only on the owner's own account; public: installable on any organization or user account). All URLs MUST be http or https.
- **FR-004**: App owners MUST be able to generate keys (private key shown once, in PEM, never stored), see each key's fingerprint and last use, and delete keys with immediate effect. At most two active keys per app.
- **FR-005**: Registration MUST show App ID and client credentials; the client secret is shown once and can be regenerated.
- **FR-006**: Permissions MUST be per category as none/read/write: metadata (always read), contents, issues, pull requests, commit statuses, releases, packages, and organization members (read only), applied per repository.

**Authentication and tokens**

- **FR-007**: App endpoints MUST accept only a signed app assertion (RS256, `kid` = key fingerprint, `iss` = App ID, `iat`, `exp` ≤ 10 minutes after `iat`, 60 seconds clock tolerance). The key MUST belong to the app named in `iss`.
- **FR-008**: Installation tokens MUST be issued for one installation, expire one hour after issue (configurable, never above one hour), and act as the bot account. Permissions MUST be computed at issue from the app's approved permissions and the installation's repository selection. A token request MAY narrow repositories and permissions and MUST be rejected if it asks for more.
- **FR-009**: Installation tokens MUST work on REST API, Git over HTTP, LFS and package registry, limited to their repositories and permissions, and MUST NOT grant site administration, account settings, token/app management or installation management.
- **FR-010**: Suspension (installation or instance-wide), uninstallation, repository removal from the selection, and app deletion MUST take effect immediately for all already-issued tokens. Other app-owner changes apply from the next token (at most one hour for reductions).
- **FR-011**: An app MUST be able to list its repositories-in-scope and revoke its current token.
- **FR-012**: Everything created by an installation token MUST be attributed to the bot account.

**Installation and approval**

- **FR-013**: Installing MUST show permissions and events in plain language and require a repository selection (all or selected) before anything is granted. Installing on an organization requires its owners; on a user account, that user.
- **FR-014**: After installation the browser MUST be redirected to a registered callback URL with the installation id.
- **FR-015**: Expansion of an app's permissions or events MUST NOT apply to existing installations until an installation owner approves; owners MUST be notified and see **Updated** markers (this supersedes any reading of the PRD where expansions apply silently).
- **FR-016**: Owners MUST be able to change the repository selection, suspend, unsuspend and uninstall. Repository admins MUST be able to see installations covering their repository and request an app, notifying the account owners.
- **FR-017**: A public-app directory MUST list public apps with name, logo, description and owner.

**Acting for users**

- **FR-018**: Users MUST be able to authorize an app through the standard sign-in/consent flow, using the app's client credentials and callback URLs, receiving an 8-hour token (configurable) with a 30-day refresh token.
- **FR-019**: A user token's access on a repository MUST be the lower of the user's own access and the installation's permission, and only on repositories covered by an installation of the app that are visible to the user.
- **FR-020**: Content created with a user token MUST show the user as author with a "via <app>" badge. Users MUST be able to review and revoke authorized apps.

**Events**

- **FR-021**: Apps MUST subscribe once to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository, member.
- **FR-022**: Deliveries MUST only be sent for repositories covered by the installation, only while the installation is active and the app not suspended, and only for events whose category the approved permissions cover. They MUST use the existing repository-webhook payload shape plus the installation id and account, be signed with the app's webhook secret, use the instance's existing webhook delivery behavior (host policy, retries), appear in Recent deliveries visible to app owners, and support redelivery.
- **FR-023**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added/removed) MUST always be delivered.

**Branch protection and statuses**

- **FR-024**: Bots of apps installed on a repository's owner and covering the repository MUST be selectable for push, merge and bypass allowlists; an entry grants nothing beyond the installation's permissions and ceases to apply when the installation is suspended or removed.
- **FR-025**: Apps with commit-status write permission MUST be able to post commit statuses that can be required checks.

**Manifest**

- **FR-026**: Signed-in users MUST be able to submit a manifest (name, url, description, logo_url, hook_attributes, redirect_url, callback_urls, public, default_permissions, default_events) to user or organization routes and see a confirmation page first; submission alone MUST NOT create an app.
- **FR-027**: Confirmation MUST download the logo (10-second timeout, size limit configurable with 1 MB default, up to five redirects), convert it to 256×256, and store it locally; the same applies when an owner later changes the logo URL.
- **FR-028**: Unusable fields MUST be shown with the problem and received value; logo problems include HTTP status, content type and, only where the host is permitted and the content is text, the first 2 KB. Logo problems do not block creation; other field problems do.
- **FR-029**: **Create app** MUST create the app and first key and redirect to the redirect URL with a single-use code valid 10 minutes, exchangeable without sign-in for App ID, client credentials, webhook secret and private key.

**Administration, audit, metrics**

- **FR-030**: Instance configuration MUST offer: enable/disable Apps, allow ordinary users to register apps, installation token lifetime (max 1h), user token lifetime, apps per owner, logo size limit.
- **FR-031**: Site administrators MUST have an Apps page to see and suspend/unsuspend any app. Bots are managed there, not in the ordinary user list.
- **FR-032**: The audit log MUST record app create/update (changed fields)/delete, key create/delete, installation create/delete/suspend/unsuspend, repository selection updates, approval of expanded permissions, and installation-token issue (installation, repository count, permissions).
- **FR-033**: The product MUST expose counts of apps, active installations, tokens issued per hour, delivery success rate, and machine users deactivated after a matching app was installed.
- **FR-034**: The existing OAuth2 applications and personal access tokens MUST continue to work unchanged.

### Key Entities

- **App**: owner, slug, name, description, homepage, logo, permissions, events, webhook settings, callback URLs, visibility, bot account, client credentials.
- **App key**: fingerprint, creation and last-use time; public half only retained.
- **Installation**: app, account, repository selection, approved permissions and events, installer, suspension state.
- **Installation token**: installation, repositories, permissions, expiry; revocable.
- **User authorization**: user, app, consent and tokens; revocable.
- **Manifest code**: single-use, 10-minute code tied to the created app.
- **Bot account**: identity `<slug>[bot]` that authors app activity.
- **Delivery**: one event sent to one installation, with status, history and redelivery.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app and generate a key in under 5 minutes; from a manifest, in under 1 minute.
- **SC-002**: An owner can install an app on a chosen set of repositories in under 2 minutes, and every permission the app holds is visible on the install screen.
- **SC-003**: After an owner suspends or uninstalls an app, 100% of requests with previously issued tokens are rejected within 5 seconds.
- **SC-004**: No credential sent with an API request remains valid longer than 8 hours (installation tokens 1 hour); the app's private key is never retrievable after its first display.
- **SC-005**: In testing, 0 requests succeed on repositories outside an installation's selection, and 0 events are delivered for them.
- **SC-006**: A user-authorized app never exceeds the acting user's own access in 100% of tested permission combinations.
- **SC-007**: Token issuance completes in under 1 second for 95% of requests, and events reach apps within 10 seconds of occurring for 95% of deliveries under normal load.
- **SC-008**: Within 5 months of release (June 2027), design partners deactivate at least 30% of their machine users in favor of apps.
- **SC-009**: At least 90% of manifest problems reported by developers are resolved from the confirmation page alone, without support contact.

## Assumptions

- **Suspension is immediate (resolves a PRD conflict)**: The PRD says issued tokens stay valid until expiry so running jobs finish, yet also requires instant cut-off. This spec chooses immediate cut-off (goal G4); apps should retry with a new token after unsuspension.
- **Expansions need approval (resolves a PRD gap)**: The PRD applies app-owner changes to installations with only a notification. This spec requires owner approval for added or raised permissions and added events so owners decide what an app can reach.
- **User tokens use the lower of user and installation access (resolves a PRD gap)**: Giving user tokens the installation's permissions would let a read-only user write through an app.
- **Events honor the repository selection**: The PRD's delivery query only filters by account; deliveries are additionally limited to covered repositories and permitted event categories.
- **Key must match issuer**: Added to prevent one app impersonating another.
- **Outbound requests**: Logo downloads and app webhooks follow the instance's existing outbound host policy; internal artifact servers need an administrator to allow them. Manifest-page excerpts appear only for permitted hosts.
- **Open questions resolved**: (1) Install counts are visible only to the app owner and site admins. (2) Separate admin Apps page; no Apps filter in the user list. (3) Check runs and the check-run event are deferred to the next release (no check-run concept exists today); 1.29 covers commit statuses. (4) The UI says "bot account".
- **Configuration limits**: The per-owner app limit is configurable (PRD states both fixed and configurable); token lifetime settings above one hour are capped.
- **Registration switch**: Turning off user registration does not affect organization owners or site administrators.
- **Private apps owned by an organization** are installable on that organization only.
- **Naming**: The new "Apps" area is distinct from the existing "Applications" (OAuth2) settings page.
- **Out of scope**: marketplace, billing, reviews, federation, hosting app code, Actions-based apps, fine-grained personal access tokens, and ownership transfer of apps.
- **Milestones** (M1–M4, beta from M2 behind the enable switch) are delivery sequencing and do not change scope.
- Email notifications are sent only when the instance has email configured; in-app notifications always apply.
