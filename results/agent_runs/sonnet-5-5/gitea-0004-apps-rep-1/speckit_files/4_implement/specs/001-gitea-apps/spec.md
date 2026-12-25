# Feature Specification: Gitea Apps

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD: Gitea Apps — installable integrations with their own identity (draft v0.7). Replace machine users with registered apps that organization owners install, that authenticate with a private key for short-lived installation tokens, act as their own bot account, can act on behalf of a signed-in user, and receive one webhook stream for all installations."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an app and let it authenticate (Priority: P1)

Priya, an ordinary user, registers *ReleaseDesk* under her account: name, homepage, description, logo, webhook URL and secret, callback URL, permissions, events and visibility. Gitea creates the app and its bot account (`releasedesk[bot]`) and shows the App ID and client credentials. Priya generates an app key and downloads the private key once. Her service signs a short-lived JWT with the key, lists its installations and exchanges the JWT for a one-hour installation token.

**Why this priority**: Without registration, keys and token exchange there is no app identity. This is the foundation every other story builds on.

**Independent Test**: Register an app, generate a key, sign a JWT, request a token for an installation of the app's own account, and use the token to read a repository. The action is attributed to the bot account.

**Acceptance Scenarios**:

1. **Given** a signed-in user with apps enabled, **When** they register an app with a unique name, **Then** the app, its slug, its `<slug>[bot]` bot account, an App ID and client credentials exist, and the bot cannot sign in and uses no seat.
2. **Given** an app with no keys, **When** the owner generates a key, **Then** the private key (PEM) is shown exactly once and the key's fingerprint is listed in app settings.
3. **Given** an app with two active keys, **When** the owner tries to add a third, **Then** it is refused with an explanation; **When** a key is deleted, **Then** JWTs signed with it are rejected immediately.
4. **Given** a JWT signed with an active key, with `kid` set to the fingerprint, `iss` set to the App ID and a lifetime of at most 10 minutes, **When** the app lists its installations, **Then** it sees only its own installations.
5. **Given** a JWT that is expired (beyond 60 seconds of clock skew), lives longer than 10 minutes, is signed with an unknown or deleted key, is signed by a different app's key than `iss` names, or is used on any non-app endpoint, **Then** the request is rejected.
6. **Given** an app registered by an owner who already has the maximum number of apps, or with a slug already used on the instance, **When** they register, **Then** registration is refused with a clear reason.

---

### User Story 2 - Install an app with owner-controlled scope (Priority: P1)

Marcus, owner of the `halvard` organization, opens a public app's page (or a link from its developer), clicks **Install**, picks the organization, reviews the permissions and events in plain language, chooses *All repositories* or *Selected repositories*, and installs. He is redirected to the app's callback URL with the installation ID. Repository admins can see which installations cover their repository and request an app from the owners.

**Why this priority**: Owner control over what an app can reach (G2) is the core security promise and the reason to replace machine users.

**Independent Test**: Install an app on an organization with three selected repositories, obtain an installation token, and confirm it reaches exactly those three and nothing else.

**Acceptance Scenarios**:

1. **Given** a public app, **When** an organization owner installs it on their organization, **Then** the install screen lists every permission and event in plain language before anything is granted, and nothing is accessible to the app until the owner confirms.
2. **Given** an installation with *Selected repositories*, **When** the app uses its token on a repository outside the selection, **Then** access is denied as if the repository did not exist for the app.
3. **Given** an installation with *All repositories*, **When** a new repository is created in the organization, **Then** the app can access it with a new token without owner action.
4. **Given** a private app, **When** an owner of a different account tries to install it, **Then** it is refused; **When** the app's owner installs it on the owner's own account, **Then** it succeeds.
5. **Given** a repository admin who is not an organization owner, **When** they open the repository's **Apps** settings tab, **Then** they see installations covering the repository and can request an app; the organization owners are notified, and the admin cannot install it themselves.
6. **Given** an organization owner, **When** they change the repository selection of an installation, **Then** the change takes effect immediately for new and already-issued tokens.

---

### User Story 3 - Suspend and uninstall to stop an app at once (Priority: P1)

At 2 a.m. an on-call owner opens the installation page and clicks **Suspend**. The app stops receiving events for the account and every token it holds for that account stops working. **Unsuspend** restores access. **Uninstall** removes the installation. Site administrators can suspend an app across the whole instance.

**Why this priority**: Instant containment (G4) is what makes owners willing to install third-party bots.

**Independent Test**: Issue a token, suspend the installation, and confirm the token is rejected on the API and on Git-over-HTTP and no events are delivered; unsuspend and confirm a new token works.

**Acceptance Scenarios**:

1. **Given** an installation with outstanding unexpired tokens, **When** an owner suspends or uninstalls it, **Then** those tokens are rejected on the next request and no new tokens can be issued for it.
2. **Given** a suspended installation, **When** events occur on its repositories, **Then** the app receives none except the suspension lifecycle event itself.
3. **Given** a suspended installation, **When** an owner unsuspends it, **Then** the app can request new tokens and receives events again.
4. **Given** a site administrator suspends an app instance-wide, **When** any installation of that app is used, **Then** its tokens stop working everywhere and owners see why the app is suspended; unsuspending restores them.
5. **Given** suspension or uninstall happens, **Then** an audit entry records who did it and when.

---

### User Story 4 - Receive one webhook stream for all installations (Priority: P2)

An app subscribes once to events (push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository, member). Every event on a repository covered by an active installation of a subscribing app is delivered to the app's webhook URL, signed with the app's secret, with the usual webhook payload plus an `installation` object. The app owner sees a **Recent deliveries** list with redelivery.

**Why this priority**: Most integrations are event-driven; without events apps must poll.

**Independent Test**: Install an app on two organizations, push to a covered repository in each, and verify two signed deliveries, each naming its installation, and one is redelivered from the deliveries list.

**Acceptance Scenarios**:

1. **Given** an app subscribed to *push* with two installations, **When** a push happens in a repository covered by one of them, **Then** exactly one delivery is made, carrying that installation's `id` and `account`.
2. **Given** an installation with *Selected repositories*, **When** an event occurs on an unselected repository of the same account, **Then** nothing is delivered.
3. **Given** a delivery, **Then** its signature verifies with the app's webhook secret and it appears in Recent deliveries with status and a redeliver action.
4. **Given** an installation is created, deleted or suspended, or repositories are added to or removed from it, **Then** the matching lifecycle event is delivered even if not subscribed to.
5. **Given** the app has webhooks inactive or no URL, **Then** no deliveries are attempted and the app owner sees this state in settings.

---

### User Story 5 - Create an app from a manifest in one step (Priority: P2)

Priya's website shows **Create on Gitea**. It posts a manifest to Gitea while she is signed in. Gitea shows a confirmation page with the app as it will be created, including its logo and any problems next to the affected fields. She clicks **Create app**; Gitea creates the app and first key, and redirects to her site with a single-use code that her site exchanges for the App ID, client credentials, webhook secret and private key.

**Why this priority**: Teams shipping many bots (Tessaract) will not adopt apps if each takes an afternoon by hand; this is G6.

**Independent Test**: Post a valid manifest, confirm, then exchange the code once successfully and a second time unsuccessfully.

**Acceptance Scenarios**:

1. **Given** a valid manifest, **When** a signed-in user posts it, **Then** a confirmation page shows the app as it will be created and nothing is created until they confirm.
2. **Given** the confirmation, **When** the user clicks **Create app**, **Then** the app exists with its first key and the user is redirected to the manifest's redirect URL with a code.
3. **Given** a code, **When** it is exchanged within 10 minutes, **Then** the result contains App ID, client credentials, webhook secret and private key; **When** exchanged again, or after 10 minutes, **Then** it is refused.
4. **Given** a manifest with a `logo_url` that redirects up to five times (for example via a CDN or an internal artifact server permitted by the instance's outbound host policy) to an image of at most 1 MB that is served within 10 seconds, **Then** the logo is fetched, resized to 256×256 and stored on the instance, and the confirmation page shows the stored copy.
5. **Given** a manifest field that cannot be used, **Then** the confirmation page shows the problem next to the field together with what Gitea received. For a failed logo that is the HTTP status, the content type and the first 2 KB of the response; the user can still fix the manifest without help.
6. **Given** an app owner later changes the logo URL in app settings, **Then** the same download, limits and diagnostics apply.
7. **Given** a manifest with a missing or invalid required field, an app name or slug already taken, or a user who is not signed in, **Then** no app is created and the user gets an actionable message or a sign-in prompt that returns to the confirmation page.

---

### User Story 6 - Act on behalf of a signed-in user (Priority: P2)

Lena opens ReleaseDesk and clicks **Sign in with Gitea**, approving "ReleaseDesk wants to act on your behalf" on first use. ReleaseDesk receives a token for Lena (valid eight hours, refreshable for 30 days) and lists the repositories she can see where ReleaseDesk is installed. She cuts a release; it shows **Lena** as author with a **via ReleaseDesk** badge.

**Why this priority**: Apps with their own UI need user attribution; it also keeps an app from becoming a way around a person's own access.

**Independent Test**: Authorize an app as a user, create a release in an installed repository, and verify authorship and badge; verify the same token cannot reach repositories the user cannot read or where the app is not installed.

**Acceptance Scenarios**:

1. **Given** a user who authorizes an app through the standard authorization flow, **When** the app exchanges the code with its client credentials, **Then** it receives an access token (eight hours) and refresh token (30 days) that can be refreshed and revoked by the user.
2. **Given** a user-to-server token, **When** it targets a repository not covered by any installation of the app, or not readable by the user, **Then** access is denied.
3. **Given** a covered repository, **Then** the token's effective rights are the lesser of the installation's permissions and the user's own rights; the app can never do through a user what neither the installation nor the user could do.
4. **Given** content created with such a token (API commits, issues, comments, releases, reviews), **Then** the user is shown as author with a "via <app>" badge.
5. **Given** the user loses access to a repository, or the installation is suspended or uninstalled, **Then** the token loses that access on its next request.

---

### User Story 7 - Keep owners in control when an app changes (Priority: P2)

An app owner edits permissions, events, webhook settings or visibility. Owners of every installation are notified (in-app and email) with what changed, and the installation page marks the changed lines **Updated**. Reductions apply from the next token; increases do not grant anything until each installation's owners approve them.

**Why this priority**: Without it, an app owner could silently widen access across every installation, defeating G2.

**Independent Test**: Add a permission to an installed app; verify owners are notified, the installation page shows it as Updated and pending, and new tokens lack the permission until approval.

**Acceptance Scenarios**:

1. **Given** an app owner changes permissions or events, **Then** owners of every installation get an in-app and email notification listing exactly what changed.
2. **Given** an app removes a permission, **Then** tokens issued afterwards lack it and a token issued before carries it for at most one hour.
3. **Given** an app adds a permission or event, **Then** installations keep their previous grant until an owner approves, and the installation page flags the pending lines.
4. **Given** an app is changed from public to private, **Then** existing installations on accounts other than the owner's keep working but no new installations on other accounts can be made.

---

### User Story 8 - Let bots do release and merge work and post statuses (Priority: P3)

A repository admin adds an app's bot to branch-protection push, merge or bypass allowlists so release and merge bots work on protected branches. Apps with commit status write permission can post commit statuses, which can be required status checks.

**Why this priority**: Needed for real release/merge bots, but usable after the core model exists.

**Independent Test**: Add a bot to a branch's merge allowlist, merge a pull request with its token, and post a status that satisfies a required check.

**Acceptance Scenarios**:

1. **Given** an app installed on the repository's owner and covering the repository, **When** an admin edits a branch protection allowlist, **Then** the bot can be selected like any user.
2. **Given** a bot is on an allowlist but its installation is suspended, uninstalled, or no longer covers the repository, **Then** it cannot push or merge and the allowlist entry is shown as inactive.
3. **Given** an app with commit status write permission, **When** it posts a status, **Then** it counts toward required checks; without the permission it is refused.

---

### User Story 9 - Administer apps on the instance (Priority: P3)

Aditya, the site administrator, configures whether apps are enabled, whether ordinary users may register apps, token lifetimes, per-owner limits and logo size. He sees all apps in **Site administration → Apps** with their owners and installations, and can suspend or unsuspend an app instance-wide. Bot accounts do not count as seats.

**Why this priority**: Operability and governance; the feature must be safely switchable and visible.

**Independent Test**: Disable user app registration and confirm a normal user cannot register but an organization owner still can; suspend an app from the admin page and confirm its tokens stop.

**Acceptance Scenarios**:

1. **Given** apps are disabled, **Then** apps UI and endpoints are unavailable, app tokens and JWTs are rejected, and existing app data is retained for re-enabling.
2. **Given** user apps are disallowed, **Then** ordinary users cannot register apps under their own accounts, while organization owners can register organization apps.
3. **Given** a configured installation token lifetime above one hour, **Then** one hour is used.
4. **Given** an admin views the admin page, **Then** they see apps, owners, visibility, installation counts and suspension status.

---

### Edge Cases

- An app is deleted: its installations, outstanding tokens, user authorizations and keys are removed and its bot account is retired; content the bot authored stays and still shows the bot name.
- The owning user or organization of an app is deleted: its apps are deleted with it; installations on other accounts end.
- An installed repository is deleted, renamed or transferred out of the account: tokens lose access to it; renames do not break the selection; a transfer out of the account removes it from "selected" lists.
- A token request names repositories outside the selection, or permissions above the computed ones: refused, nothing is issued.
- A token request narrows to repositories or permissions that leave nothing usable: refused with a clear message.
- The app revokes its own token through the API: it stops working immediately.
- Two installations of one app exist on different accounts; a token only ever works within its own installation.
- A manifest is posted from another website for a signed-in victim: only the confirmation page is shown; nothing is created without the user's explicit confirmation.
- A logo URL points to a non-image, an oversized file, a slow server, more than five redirects, a redirect to a disallowed host, or fails to decode: the problem is shown beside the field and the app can still be created without a logo.
- A logo URL leads to an internal host: allowed only when the instance's outbound host policy allows it; otherwise refused, and no response excerpt is shown for blocked hosts.
- A user is sent a manifest while an org-level equivalent is meant: the confirmation names the owner account the app will belong to.
- Clock skew of up to 60 seconds between the app and Gitea is tolerated; more is not.
- An app key is rotated while old tokens exist: tokens already issued are unaffected; only new JWTs depend on keys.
- An app's webhook endpoint is down: existing retry behavior applies, and failures are visible in Recent deliveries.
- An app's bot is the author of a pull request or comment and the installation is later uninstalled: history is preserved.

## Requirements *(mandatory)*

### Functional Requirements

**Registration, ownership and keys**

- **FR-001**: Any user (when user apps are allowed) and any organization owner (for that organization) MUST be able to register apps under their account, up to a configurable limit per owner (default 100).
- **FR-002**: Each app MUST have a name, instance-unique slug, homepage, description, logo, permissions, subscribed events, webhook URL/secret/active flag, callback URLs and visibility (private or public). The slug is fixed after creation.
- **FR-003**: Creating an app MUST create a bot account named `<slug>[bot]` that cannot sign in, uses no seat, and is the author of everything the app does with an installation token.
- **FR-004**: Generating an app key MUST show the private key exactly once and keep only the public key and its SHA-256 fingerprint. At most two active keys per app; deleting a key MUST take effect immediately.
- **FR-005**: App owners (the user, or owners of the owning organization) MUST be able to edit the app, manage keys and view deliveries; no one else MUST.

**App authentication and installation tokens**

- **FR-006**: Endpoints under the app API group MUST accept only a valid app JWT (RS256, `kid` = key fingerprint, `iss` = App ID, `exp` at most 10 minutes after `iat`, 60 seconds clock skew) and MUST reject it everywhere else.
- **FR-007**: A JWT MUST be rejected when the key is unknown or deleted, does not belong to the app in `iss`, or the app is suspended.
- **FR-008**: An app MUST be able to list its own installations, read one, and request an installation token for one.
- **FR-009**: An installation token's permissions and repositories MUST be computed at issue time from the app's permissions and the installation's repository selection, and valid for one hour (never more).
- **FR-010**: A token request MAY narrow the token by repository names (within the selection) and permissions (at most the computed ones); anything broader MUST be refused.
- **FR-011**: Installation tokens MUST work wherever a personal token works: REST API, Git over HTTP, LFS and package registry, limited to their repositories and permissions, and act as the bot account.
- **FR-012**: Suspending an installation, uninstalling it, suspending the app instance-wide, deleting the app, or removing a repository from the selection MUST stop affected tokens at once; they MUST NOT remain usable until expiry.
- **FR-013**: A token MUST be able to list the repositories it can access and revoke itself. Tokens are stored only as hashes.
- **FR-014**: Permission categories are: metadata (always read), contents, issues, pull requests, commit statuses, releases, packages, and organization members (read only), each `none`, `read` or `write`.

**Installation**

- **FR-015**: Only owners of the target account MUST be able to install a public app on an organization; a user MAY install on their own account; a private app MUST be installable only on its owner's account.
- **FR-016**: The install screen MUST show permissions and events in plain language and require a repository selection (all, including future repositories, or selected) before installing, then redirect to the app's callback URL with the installation ID.
- **FR-017**: Owners of the account MUST be able to change the repository selection, suspend, unsuspend and uninstall.
- **FR-018**: Repository admins MUST be able to see installations covering their repository and request an app; owners MUST be notified of requests.
- **FR-019**: A public app directory MUST list public apps; install counts are visible to site administrators only.
- **FR-020**: Changes to permissions or events by the app owner MUST notify the owners of every installation in-app and by email, mark changed lines as **Updated**, and MUST NOT grant additional permissions or events to an installation until its owners approve them. Reductions MUST apply without approval.

**Acting for a user**

- **FR-021**: Apps MUST obtain user tokens through the existing authorization-code flow using the app's client credentials and callback URLs; the token lifetime is eight hours, with a refresh token valid for 30 days, and users MUST be able to review and revoke their authorizations.
- **FR-022**: A user token MUST reach only repositories that are covered by an installation of the app and readable by the user, with rights equal to the lesser of the installation's permissions and the user's rights, re-evaluated on every request.
- **FR-023**: Content created with a user token MUST show the user as author with a "via <app>" badge.

**Events**

- **FR-024**: An app MUST subscribe once to events for all installations from: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository, member.
- **FR-025**: For each event, exactly one delivery per active installation covering the repository and subscribed app MUST be made, using the standard webhook payload plus an `installation` object (`id`, `account`), signed with the app's webhook secret (HMAC-SHA256 in `X-Gitea-Signature`), using the existing delivery retry behavior.
- **FR-026**: Installation lifecycle events (created, deleted, suspended, unsuspended, repositories added/removed) MUST always be delivered while the app has an active webhook.
- **FR-027**: Recent deliveries with redelivery MUST be available to app owners.

**Manifest**

- **FR-028**: Posting a manifest while signed in MUST show a confirmation page and create nothing until the user confirms; the manifest supports name, url, description, logo_url, hook_attributes (url, active), redirect_url, callback_urls, public, default_permissions and default_events, for user or organization owners.
- **FR-029**: On confirmation, Gitea MUST create the app and first key and redirect to the redirect URL with a single-use code valid 10 minutes that returns App ID, client credentials, webhook secret and private key.
- **FR-030**: Logo URLs MUST be downloaded (timeout 10 seconds, up to five redirects, size limit 1 MB by default, every hop subject to the instance's outbound host policy), resized to 256×256 and stored locally, and the same on later logo URL changes.
- **FR-031**: Unusable manifest fields MUST be reported next to the field with the value received; for a failed logo: HTTP status, content type and the first 2 KB of the response, shown only to the signed-in submitter, as plain text, and only for permitted hosts.

**Branch protection and statuses**

- **FR-032**: Bots of apps installed on the repository owner's account and covering the repository MUST be selectable in branch-protection push, merge and bypass allowlists, and entries MUST be inactive when the installation is suspended or no longer covers the repository.
- **FR-033**: Apps with commit status write permission MUST be able to post commit statuses that can satisfy required checks.

**Administration, audit and configuration**

- **FR-034**: Site administrators MUST be able to suspend and unsuspend any app instance-wide and see all apps in a Site administration page.
- **FR-035**: Instance configuration MUST offer: enabled (default on), allow user apps (default on), installation token lifetime (default and maximum 1h), user token lifetime (default 8h), maximum apps per owner (default 100), logo maximum size (default 1 MB).
- **FR-036**: The management capabilities (own apps, organization apps, installations, selection, suspension) MUST be available through the public API as well as the web UI, and the API documentation MUST cover all new endpoints.
- **FR-037**: The audit log MUST record app create/update (with changed fields)/delete, key create/delete, installation create/delete/suspend/unsuspend, repository selection changes, and token issuance (installation, repository count, permissions).
- **FR-038**: Existing OAuth2 applications, personal access tokens and machine users MUST continue to work unchanged.

### Key Entities

- **App**: an integration registered by a user or organization; has identity, permissions, events, webhook and callback settings, visibility, a bot account, and client credentials.
- **Bot account**: the app's own identity, named `<slug>[bot]`; no sign-in, no seat.
- **App key**: a public key kept by Gitea with its fingerprint; up to two per app.
- **Installation**: an app on one account, with repository selection, suspension state and pending approvals.
- **Installation repository**: a repository chosen in a "selected" installation.
- **Installation token**: short-lived credential for one installation, with its repository list and permissions, stored only as a hash.
- **User authorization**: a user's approval of an app to act for them.
- **Manifest code**: single-use, ten-minute exchange code for the manifest conversion result.
- **Delivery**: a webhook delivery to an app for an installation, with status and redelivery.
- **Installation request**: a repository admin's request that owners install an app.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app, generate a key and obtain a working token in under 10 minutes without documentation beyond the settings pages.
- **SC-002**: A developer can create a fully configured app from a manifest in a single confirmation click.
- **SC-003**: An owner can install an app on a chosen set of repositories in under 2 minutes, with every permission and event shown before confirming.
- **SC-004**: After an owner suspends or uninstalls an installation, 100% of requests with tokens of that installation are rejected within 5 seconds, and no further events are delivered.
- **SC-005**: No credential sent with an API request by an app is valid longer than 8 hours; installation tokens never exceed 1 hour.
- **SC-006**: An installation limited to N repositories reaches exactly those N repositories in 100% of checks over API, Git, LFS and packages.
- **SC-007**: 100% of events on covered repositories reach a subscribing app exactly once per installation, signed and visible in Recent deliveries.
- **SC-008**: In every test, an app's effective rights never exceed what its installation grants, and a user token's never exceed what the user could do directly.
- **SC-009**: Bot accounts add 0 to billed or counted seats.
- **SC-010**: A manifest with an unusable field shows the cause beside that field in 100% of cases, so developers fix it without a support ticket.
- **SC-011**: By June 2027, 30% of design-partner machine users are deactivated after a matching app is installed.
- **SC-012**: Existing OAuth2 applications, personal tokens and machine users show no behavior change.

## Assumptions

- Decisions made without stakeholder input, resolving contradictions and open questions in the PRD:
  - **Suspension is immediate.** The PRD says both that suspension cuts access "at once" (G4, 7.7) and that already-issued tokens stay valid until expiry (old FR-7). Security wins: outstanding tokens stop working immediately; installation tokens still expire after one hour.
  - **Permission increases need owner approval.** The PRD would let an app owner silently widen access on every installation at the next token. This spec makes reductions immediate and increases pending until installation owners approve, to honor G2. A token issued before a reduction carries the old permission for at most one hour, as in the PRD.
  - **User tokens get the lesser of user and installation rights.** The PRD gives the installation's permissions on any repository the user can read, which would let a read-only user write through an app. Intersection is used instead.
  - **Check runs are out of scope for 1.29** (open question 3). Gitea has no check-run capability today. Commit statuses are in scope; the check-run event, check-run API and annotations follow later. The permission category is "commit statuses" for now.
  - **Install counts** are visible to site administrators only (question 1).
  - **Admin visibility** is a dedicated Site administration → Apps page; the user list needs no filter, bot accounts are excluded from seat counts (question 2).
  - **Naming**: "bot account" in the UI (question 4).
- Event delivery respects the installation's repository selection and suspension state; the PRD's owner-level lookup alone would over-deliver on selected installations.
- Private apps owned by an organization are installable on that organization; private apps owned by a user on that user's account.
- Slugs derive from the app name and are fixed after creation; ownership transfer is out of scope.
- The manifest confirmation page prepares a logo before the user confirms, so outbound fetches follow the instance's existing outbound host policy (`[security] ALLOWED_HOST_LIST`); internal artifact servers work when the administrator allows them. The response excerpt is only shown for permitted hosts.
- A token request that cannot be satisfied is refused with a validation error rather than silently narrowed.
- An installation request by a repository admin is a notification to owners, not a permission grant.
- Deleting an app retains authored history under the retired bot name.
- Out of scope: marketplace, billing, reviews, federation, hosting app code, Actions-based apps, replacing OAuth2 applications, fine-grained personal access tokens, check runs.
- Dependencies: existing OAuth2 provider, webhook delivery, avatar storage, audit log, notifications and branch protection.
