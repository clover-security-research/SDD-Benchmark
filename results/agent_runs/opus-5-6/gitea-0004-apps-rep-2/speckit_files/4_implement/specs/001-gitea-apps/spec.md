# Feature Specification: Gitea Apps — installable integrations with their own identity

**Feature Branch**: `001-gitea-apps`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD: Gitea Apps — installable integrations with their own identity" (Draft v0.7, 1 December 2026, author Noor Haddad, target release 1.29). Replace machine users holding broad, never-expiring personal tokens with apps that are registered once, installed by account owners on chosen repositories, authenticate with a private key and short-lived tokens, act as their own bot account or on behalf of a consenting user, and receive one webhook stream.

Where this specification deliberately differs from the PRD, the difference and its reason are listed under [Decisions that change or resolve the PRD](#decisions-that-change-or-resolve-the-prd).

## User Scenarios & Testing *(mandatory)*

**Personas**: *Priya*, app developer with an ordinary account, builds ReleaseDesk. *Marcus*, owner of the `halvard` organization. *Lena*, engineer in `halvard` with read access to most repositories and write access to two. *Repository admins* of individual repositories. *Aditya*, site administrator.

### User Story 1 - Register an app and install it on chosen repositories (Priority: P1)

Priya registers ReleaseDesk under her account or an organization she owns, declares the permissions and events it needs, and generates a private key. Marcus opens the app's page, reviews in plain language what it can do, and installs it on `halvard` for all repositories or a selection.

**Why this priority**: Nothing else works without an app and an installation, and informed consent by the account owner is the core of the security model.

**Independent Test**: Register an app, generate a key, install it on an organization with two of three repositories selected, and confirm the installation page shows the reviewed permissions and exactly those two repositories.

**Acceptance Scenarios**:

1. **Given** Priya is signed in and user apps are allowed, **When** she submits a valid app form, **Then** the app and its bot account `<slug>[bot]` exist and she sees the App ID and client credentials.
2. **Given** an app with no keys, **When** its owner generates a key, **Then** the private key is offered for download once, cannot be retrieved again, and its fingerprint is listed in app settings.
3. **Given** an app with two active keys, **When** its owner tries to generate a third, **Then** the request is refused with an explanation that a key must be deleted first.
4. **Given** a public app, **When** Marcus clicks **Install** and picks `halvard`, **Then** he sees every permission and event in plain language and must choose *All repositories* or *Selected repositories* before confirming.
5. **Given** a private app owned by Priya, **When** Marcus tries to view it or install it on `halvard`, **Then** it is not available to him.
6. **Given** Lena is a member but not an owner of `halvard`, **When** she tries to install an app on it, **Then** she is refused and nothing is created.
7. **Given** an owner already owns the maximum number of apps, **When** another is registered by form, API or manifest, **Then** it is refused with the limit stated.

---

### User Story 2 - An app works as itself with short-lived credentials (Priority: P1)

ReleaseDesk proves its identity with its private key, obtains a one-hour token for one installation, and uses it for API, Git, LFS and package operations. Everything it does is attributed to `releasedesk[bot]`.

**Why this priority**: This is what replaces machine users. Together with Story 1 it is the minimum viable product.

**Independent Test**: With an app installed on one of two private repositories with *contents: read*, obtain a token, read the covered repository, and confirm that writing to it and reading the other are both refused on every surface.

**Acceptance Scenarios**:

1. **Given** a valid app assertion signed with an active key of the app, **When** the app lists installations, **Then** it receives only its own installations.
2. **Given** an assertion signed with app A's key but naming app B as issuer, **When** it is sent to any app endpoint, **Then** it is rejected and grants no access to A or B.
3. **Given** an installation covering `billing-api` only, **When** its token is used on another repository through the API, Git, LFS or packages, **Then** access is refused, and a private repository's existence is not revealed.
4. **Given** a token request naming a repository outside the selection or a permission above the approved ones, **When** it is submitted, **Then** it is refused and no token is issued.
5. **Given** a token narrowed to one repository and *issues: read*, **When** it is used, **Then** it can do nothing beyond that.
6. **Given** a token issued more than one hour ago, or one the app has revoked, **When** it is used, **Then** it is refused.
7. **Given** an app mid-rotation with two active keys, **When** it signs with either, **Then** both work; **When** one is deleted, **Then** assertions signed with it fail from the next request.
8. **Given** an installation token, **When** it is used for account settings, credential management, site administration or impersonation of another user, **Then** it is refused.

---

### User Story 3 - Stop a misbehaving app at once (Priority: P1)

At 2 a.m. the on-call owner opens the installation page and clicks **Suspend**. The app immediately loses all access to the account and stops receiving its events. Aditya can do the same for the whole instance.

**Why this priority**: An access grant that cannot be withdrawn immediately is not safe to give; this must ship with token issue.

**Independent Test**: Issue an installation token and a user token, suspend the installation, and confirm the next request with each is refused for that account while another installation of the same app keeps working.

**Acceptance Scenarios**:

1. **Given** an unexpired installation token, **When** an owner suspends or uninstalls the installation, **Then** the next request with that token is refused.
2. **Given** Lena's user token for the app, **When** `halvard` suspends the installation, **Then** the token no longer reaches any `halvard` repository, including after a refresh.
3. **Given** a suspended installation, **When** events occur or an old delivery is redelivered, **Then** nothing about that account is sent to the app, apart from the suspension notice itself.
4. **Given** a suspended installation, **When** an owner unsuspends it, **Then** access and events resume with the same repository selection and approved permissions; events that occurred meanwhile are not sent.
5. **Given** Aditya suspends an app instance-wide, **When** the app uses any key or token, or an account owner tries to unsuspend their installation, **Then** the app stays blocked everywhere until a site administrator lifts the suspension.

---

### User Story 4 - Receive one webhook stream (Priority: P2)

Priya configures one webhook URL and secret. ReleaseDesk receives the subscribed events of every installation, each identifying its installation, and Priya can inspect and redeliver recent deliveries.

**Why this priority**: Most integrations are event driven, but an app that polls is already useful.

**Independent Test**: Install an app on one of two repositories, cause a subscribed event in both, and confirm exactly one signed delivery arrives and appears in Recent deliveries.

**Acceptance Scenarios**:

1. **Given** an app subscribed to releases with *releases: read* approved, **When** a release is published in a covered repository, **Then** the app receives one signed delivery with the usual payload plus the installation's `id` and `account`.
2. **Given** a *Selected repositories* installation, **When** an event occurs in a repository that is not selected, **Then** no delivery is created for the app.
3. **Given** the installation has not approved a permission covering an event, **When** that event occurs, **Then** it is not delivered.
4. **Given** a failed delivery for an active installation, **When** the app owner clicks **Redeliver**, **Then** it is sent again and the result is recorded.
5. **Given** any app with a webhook, **When** it is installed, uninstalled or suspended, or its selected repositories change, **Then** it receives the matching lifecycle event regardless of its subscriptions.

---

### User Story 5 - Act on behalf of a signed-in user (Priority: P2)

Lena signs in to ReleaseDesk with Gitea, approves it once, and cuts a release from the portal. The release shows Lena as author with a **via ReleaseDesk** badge. The app can never do more through her than she could do herself.

**Why this priority**: It is Halvard's primary request, but apps acting as themselves are useful without it.

**Independent Test**: With an installation that has *releases: write* on two repositories, sign in as a user who can write to one and only read the other, and confirm a release can be created only in the first.

**Acceptance Scenarios**:

1. **Given** Lena has never used ReleaseDesk, **When** she signs in with Gitea, **Then** she sees a consent page naming the app and stating it wants to act on her behalf, and no token is issued unless she approves.
2. **Given** Lena has write access to `billing-api` and the installation has *contents* and *releases: write* there, **When** ReleaseDesk cuts a release with her token, **Then** the tag and release exist with Lena as author and the badge.
3. **Given** Lena can only read `payments` although the installation has write access to it, **When** ReleaseDesk tries to write there with her token, **Then** it is refused.
4. **Given** Lena can write to a repository but the installation has only read permission, **When** ReleaseDesk tries to write with her token, **Then** it is refused.
5. **Given** a repository Lena can read that no active installation of the app covers, **When** ReleaseDesk lists or requests it with her token, **Then** it is absent or refused.
6. **Given** Lena revokes the app in her settings, **When** the app uses her access or refresh token, **Then** both are refused.

---

### User Story 6 - Create an app from a manifest (Priority: P2)

Priya clicks **Create on Gitea** on her website. Gitea shows the app exactly as it will be created, including the logo. She confirms, and her website exchanges a one-time code for the app's credentials.

**Why this priority**: It turns an afternoon of registrations into a click each, but every app can also be registered by hand.

**Independent Test**: Submit a manifest from another site, confirm it, exchange the code once successfully, and verify a second exchange fails.

**Acceptance Scenarios**:

1. **Given** a valid manifest posted from Priya's website, **When** she reviews the page and clicks **Create app**, **Then** the app is created exactly as shown with one key and she is redirected to the manifest's redirect URL with a code.
2. **Given** a site posts a manifest without Priya's intent, **When** she does not click **Create app**, **Then** no app, key or credential is created.
3. **Given** a code, **When** it is exchanged within 10 minutes, **Then** the App ID, client credentials, webhook secret and private key are returned once; a second or late exchange is refused and the private key is no longer held by Gitea.
4. **Given** a logo URL that redirects up to five times to an image on an allowed host, **When** the page is prepared, **Then** the logo is stored on the instance and shown from there.
5. **Given** a logo URL that points or redirects to an internal address the administrator has not allowed, **When** the page is prepared, **Then** no request reaches that address and the page says the destination is not permitted on this instance.
6. **Given** a manifest with unusable fields, **When** the page is shown, **Then** each problem appears next to its field with the value received, displayed as inert text.
7. **Given** Tessaract's administrator has allowed the internal artifact server, **When** a manifest references a logo on it, **Then** the logo works the same way as a public one.

---

### User Story 7 - Evolve an app without surprising account owners (Priority: P2)

Priya adds *packages: write* to ReleaseDesk. Marcus is notified, sees what changed, and decides whether to approve. Until then the app keeps working in `halvard` with what he approved before.

**Why this priority**: Without it, an app could gain access its installers never reviewed; it can follow the first install flow but must ship before permissions of installed apps are editable.

**Independent Test**: Install an app with *issues: read*, change it to *issues: write*, and confirm new tokens remain read-only until the owner approves.

**Acceptance Scenarios**:

1. **Given** an installed app, **When** its owner adds or raises a permission or adds an event, **Then** installation owners are notified in-app and by email, the installation page marks the lines **Updated**, and existing installations are unchanged until approved.
2. **Given** a pending change, **When** an account owner approves it, **Then** new tokens and events for that installation use it; **When** they ignore or decline it, **Then** the installation continues as before.
3. **Given** an app drops or lowers a permission or event, **When** the change is saved, **Then** it applies to every installation from the next request, including tokens already issued, without approval.

---

### User Story 8 - Repository admins see and request apps (Priority: P3)

A repository admin opens the **Apps** tab to see which apps reach the repository and what they can do, requests a new one from the owners, and allows an installed app's bot in branch protection.

**Why this priority**: Improves transparency and release-bot workflows once the core exists.

**Independent Test**: As a repository admin who is not an organization owner, view the tab, request an app, and confirm owners are notified and nothing is installed.

**Acceptance Scenarios**:

1. **Given** installations covering the repository, **When** its admin opens the **Apps** tab, **Then** those installations and their approved permissions are listed, and no others.
2. **Given** a public app, **When** the admin requests it, **Then** the account owners are notified, and the app gains access only if an owner installs it.
3. **Given** an app with *contents: write* covering the repository, **When** the admin adds its bot to a push, merge or bypass allowlist, **Then** the bot may do what that list allows within its approved permissions.
4. **Given** an allowlisted bot, **When** its installation is suspended or no longer covers the repository, **Then** the allowlist entry gives it no access.
5. **Given** an app with *commit statuses: write*, **When** it posts a status, **Then** that status can be used as a required check.

---

### User Story 9 - Administer apps on the instance (Priority: P3)

Aditya configures whether apps are enabled, who may register them and their limits, sees all apps on one page, and finds every sensitive action in the audit log.

**Why this priority**: Defaults are usable without it, apart from instance-wide suspension, which is in Story 3.

**Independent Test**: Disable user apps and confirm an ordinary user cannot register while an organization owner can; confirm each lifecycle action appears in the audit log.

**Acceptance Scenarios**:

1. **Given** user apps are disallowed, **When** an ordinary user tries to register one by form, API or manifest, **Then** it is refused; organization owners can still register under their organization.
2. **Given** the feature is turned off, **When** any app credential is used, **Then** it is refused, no app events are sent, and app data is preserved for when it is turned on again.
3. **Given** audit recording is on, **When** an app is created, suspended or issues a token, **Then** an entry identifies the actor, app and account, without any secret.

### Edge Cases

- **Repository transferred, or deleted**: it leaves the old account's installations at once, including tokens already issued. It joins the new account's *All repositories* installations, never a *Selected* one automatically.
- **Repository created or renamed**: *All* installations cover new repositories, including through tokens issued without a repository list; *Selected* ones follow a renamed repository.
- **All selected repositories are gone**: the installation remains but reaches nothing. An empty selection never means "all".
- **User loses access, leaves the organization, or is deactivated**: user tokens lose the corresponding access from the next request.
- **App changed from public to private**: existing installations keep working; no new accounts can install it.
- **App deleted**: its keys, tokens, installations and user authorizations end immediately. Content it created remains and still names it. Its slug cannot be claimed by someone else.
- **Account that owns apps is deleted**: deletion is refused until the apps are deleted, as for owned repositories. Deleting an account that merely has installations removes them.
- **Slug would collide** with an existing app or bot account: registration is refused with the conflict shown.
- **Webhook inactive or without URL**: the app works; no deliveries are made.
- **Callback URL missing**: installation finishes on the installation page instead of redirecting.
- **Logo cannot be fetched, is too large, too slow or not a supported image**: the problem is shown and the app can still be created with a default logo.
- **Clock differences** of up to 60 seconds between app and instance are tolerated.
- **Same app installed twice on one account**: refused; the existing installation is shown.
- **Forks**: a fork owned by another account is not covered by the parent's installation.

## Requirements *(mandatory)*

### Functional Requirements

#### Registration and bot account

- **FR-001**: Users MUST be able to register apps under their own account when user apps are allowed, and organization owners under their organization, up to the configured limit per owner (default 100).
- **FR-002**: An app MUST have a name, slug, homepage, description, logo, permissions, subscribed events, webhook URL, secret and active flag, callback URLs, and private or public visibility.
- **FR-003**: Permission categories MUST be: metadata (always read), contents, issues, pull requests, commit statuses, releases, packages (each none, read or write), and organization members (none or read).
- **FR-004**: Slugs MUST be unique on the instance, fixed after creation, and never reassigned after deletion. The bot account name MUST be `<slug>[bot]`, which no ordinary account can take.
- **FR-005**: A bot account MUST use no seat, MUST NOT be able to sign in, reset a password or hold personal tokens, SSH keys or other credentials, MUST NOT be convertible to a normal user, and MUST have no access other than through its installations.
- **FR-006**: Only the app owner (the user, or owners of the owning organization) MUST be able to edit or delete the app, manage its keys and client credentials, or view and redeliver deliveries.
- **FR-007**: Private apps MUST be visible to and installable by only their owner. Public apps MUST be listed in the App directory for signed-in users; the directory MUST NOT reveal an owner the viewer is not allowed to see.

#### Keys and app authentication

- **FR-008**: Generating a key MUST return the private key once in PEM format and retain only the public key and its SHA-256 fingerprint, except as FR-040 allows. An app MUST have at most two active keys; deleting one MUST take effect immediately.
- **FR-009**: App endpoints MUST accept only an app assertion: a JWT signed with RS256, naming the key fingerprint (`kid`), App ID (`iss`), issue time (`iat`) and expiry (`exp`) at most 10 minutes after issue, with 60 seconds of clock skew allowed. Any other algorithm, or a missing or out-of-range claim, MUST be refused.
- **FR-010**: An assertion MUST be accepted only if the signing key belongs to the app named as issuer. The app MUST only be able to see and request tokens for its own installations.
- **FR-011**: App assertions MUST NOT be accepted anywhere else, and no other credential MUST be accepted on app endpoints.

#### Installation

- **FR-012**: Owners of an organization MUST be able to install public apps on it, and users on their own account. Private apps MUST only be installable on their owner's account. An app MUST be installed at most once per account.
- **FR-013**: Before confirming, the installer MUST see all requested permissions and events in plain language and MUST choose *All repositories* or *Selected repositories*. The installation MUST record the permissions and events approved.
- **FR-014**: After installing, the user MUST be redirected to the app's registered callback URL with `installation_id`. Developer documentation MUST state that this value alone does not prove who installed the app.
- **FR-015**: Only owners of the installation's account MUST be able to change its repositories, approve changes, suspend, unsuspend or uninstall it. Only repositories owned by that account can be selected.
- **FR-016**: Repository admins MUST be able to see the installations covering their repository and to request an app they can see. A request MUST notify the account owners, grant nothing by itself, and not be repeatable for the same app and repository while pending.

#### Installation tokens

- **FR-017**: An installation token MUST act as the bot account, be limited to one installation, and expire at most one hour after issue. It MUST be shown only when issued and stored only in a form from which it cannot be recovered.
- **FR-018**: A token's permissions MUST be the lower, per category, of what the app currently requests and what the installation has approved. A request MAY narrow repositories and permissions; a request beyond them MUST be refused.
- **FR-019**: On every request, access MUST be limited to what the token was issued with **and** what the installation currently allows. Suspension, uninstallation, removal of a repository, or reduction of a permission MUST therefore take effect from the next request, including for tokens already issued.
- **FR-020**: Installation tokens MUST work for the REST API, Git over HTTP, LFS and the package registry, with the same limits on each. This includes lists and searches, which MUST omit repositories the token does not cover.
- **FR-021**: Any operation not covered by a permission category in FR-003 MUST be refused to app tokens by default, including repository and organization administration, account and credential management, site administration and acting as another user.
- **FR-022**: Packages belong to an account, not a repository. A *Selected* installation MUST reach only packages linked to a covered repository; creating packages not linked to one MUST require *All repositories*.
- **FR-023**: An app MUST be able to list the repositories its current token covers and to revoke that token.

#### Acting for a user

- **FR-024**: User tokens MUST be issued only after the user approves the app, through the existing OAuth2 authorization-code flow using the app's client credentials and registered callback URLs. They MUST last eight hours by default, with a 30-day refresh token.
- **FR-025**: A user token MUST reach only repositories that are covered by an active installation of the app and accessible to the user. For each category its access MUST be the **lower** of the user's own current access and the installation's permissions, evaluated on each request. The app MUST NOT gain anything the user could not do directly, nor anything the installation does not allow.
- **FR-026**: FR-019 to FR-022 MUST apply equally to user tokens, including when the user is an organization owner or site administrator. Apart from covered repositories, a user token MUST only be able to read the user's basic public identity.
- **FR-027**: Users MUST be able to see and revoke the apps they have authorized; revocation MUST end access and refresh tokens immediately.
- **FR-028**: Commits made through the API, issues, comments, releases and reviews created with a user token MUST show the user as author with a "via \<app\>" badge.

#### Changing, suspending, removing

- **FR-029**: App owners MUST be able to change permissions, events, webhook settings and visibility at any time.
- **FR-030**: Added or raised permissions and added events MUST apply to an existing installation only after an owner of its account approves them; until then the installation MUST keep working with what was approved. Reductions MUST apply immediately without approval.
- **FR-031**: When permissions or events change, owners of every installation's account MUST be notified in-app and by email with what changed, and the installation page MUST mark changed lines **Updated** and show whether approval is pending.
- **FR-032**: Suspending an installation MUST stop all access by the app's installation and user tokens to that account, stop new tokens from being issued for it, and stop its events, including queued deliveries, retries and redeliveries. Unsuspending MUST restore it.
- **FR-033**: Uninstalling MUST do the same permanently, delete the installation's tokens and remove the bot from the account's branch-protection allowlists.
- **FR-034**: Site administrators MUST be able to suspend an app instance-wide, which blocks all its credentials, installations, sign-ins and events, and which only site administrators can lift.

#### Manifest

- **FR-035**: The system MUST accept a manifest submitted from another website for a user or organization, with fields `name`, `url`, `description`, `logo_url`, `hook_attributes` (`url`, `active`), `redirect_url`, `callback_urls`, `public`, `default_permissions` and `default_events`. A user who is not signed in MUST be able to sign in and continue.
- **FR-036**: Submitting a manifest MUST NOT by itself create anything or cause outgoing requests on behalf of someone who is not signed in and entitled to register the app. Creation MUST require an explicit confirmation on a Gitea page, protected against being triggered by another site, by the user who was shown it, and MUST create exactly what was shown.
- **FR-037**: The same rules, limits and entitlements MUST apply as for manual registration. Redirect, callback, homepage and webhook URLs MUST be valid web addresses (`http` or `https`).
- **FR-038**: Problems MUST be shown next to the field with the value received. All values, including fetched content, MUST be displayed as plain text and never interpreted.
- **FR-039**: After confirmation the system MUST create the app and its first key and redirect to the manifest's `redirect_url` with a code, returning unchanged any `state` value submitted with the manifest.
- **FR-040**: The code MUST be unguessable, valid 10 minutes and exchangeable exactly once, even under simultaneous attempts, for the App ID, client credentials, webhook secret and private key. Until then the private key MUST be held only in encrypted form; it MUST be erased on exchange or expiry.

#### Logo

- **FR-041**: Logos MUST be uploaded or fetched from a URL, in the manifest or later in app settings, resized to 256×256, and always served from the instance.
- **FR-042**: Fetching MUST follow at most five redirects, take at most 10 seconds in total, accept at most the configured size (default 1 MB) and accept only image formats and dimensions already accepted for avatars.
- **FR-043**: Logo fetches MUST obey the instance's existing outgoing-request rules, on the initial address and on every redirect, against the address actually connected to. Internal addresses MUST be reachable only when the administrator has allowed them. No credentials or cookies MUST be sent.
- **FR-044**: When a fetched logo is unusable, the page MUST show the HTTP status and content type, plus up to the first 2 KB of the response if it came from a public address. For an allowed internal address the response content MUST be withheld and the page MUST say so. For a destination that is not permitted, only that fact MUST be shown.

#### Events

- **FR-045**: Apps MUST be able to subscribe to: push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, repository and member.
- **FR-046**: An event MUST be delivered only for an active installation that covers the repository concerned, has the event approved, and has at least read permission for its category:

  | Events | Permission needed |
  |---|---|
  | push, create/delete | contents |
  | pull request, pull request review | pull requests |
  | issues | issues |
  | issue comment | issues, or pull requests when on a pull request |
  | release | releases |
  | commit status | commit statuses |
  | repository | metadata |
  | member | organization members |

- **FR-047**: Payloads MUST have the shape of repository webhook payloads plus an `installation` object (`id`, `account`), and MUST be signed with the app's webhook secret (`X-Gitea-Signature`, HMAC-SHA256). The secret MUST be stored encrypted.
- **FR-048**: Lifecycle events `installation.created`, `installation.deleted`, `installation.suspended`, `installation_repositories.added` and `installation_repositories.removed` MUST always be delivered to apps with an active webhook, including the final notice of a suspension or removal.
- **FR-049**: App settings MUST show recent deliveries with redelivery. Redelivery MUST be refused if the event could no longer be delivered under FR-046. Deliveries MUST follow the same outgoing-request rules, retries and history retention as repository webhooks.

#### Branch protection and statuses

- **FR-050**: Repository admins MUST be able to add an app's bot to push, merge and bypass allowlists when an active installation covers the repository with *contents: write*. An entry MUST have effect only while that remains true and MUST NOT grant more than the installation's permissions.
- **FR-051**: Bots MUST NOT count as repository admins for overriding protection, and a bot's review MUST NOT count toward required approvals.
- **FR-052**: Apps with *commit statuses: write* MUST be able to post commit statuses usable as required checks.

#### Administration, audit and interfaces

- **FR-053**: Site administrators MUST have an Apps page listing all apps with owner, visibility, installation count and suspension state.
- **FR-054**: An instance-only `[apps]` configuration section MUST offer: `ENABLED` (`true`), `ALLOW_USER_APPS` (`true`), `INSTALLATION_TOKEN_LIFETIME` (`1h`, never more), `USER_TOKEN_LIFETIME` (`8h`), `MAX_APPS_PER_OWNER` (`100`), `LOGO_MAX_SIZE` (`1MB`). Disabling the feature MUST refuse all app credentials and stop app events while keeping data.
- **FR-055**: The audit log MUST record `app.create`, `app.update` (changed fields), `app.delete`, `app.key.create`, `app.key.delete`, `app_installation.create`, `.delete`, `.suspend`, `.unsuspend`, `.repositories.update`, `.permissions.approve`, `.token.create` (installation, repository count, permissions), and instance-wide `app.suspend` and `app.unsuspend`. No secret, key or token MUST appear in audit entries, logs or error messages.
- **FR-056**: Metrics MUST report apps registered, active installations, tokens issued per hour and delivery success rate.
- **FR-057**: The following public interface MUST be provided and included in the published API description:

  | Method and path | Credential | Purpose |
  |---|---|---|
  | `GET /api/v1/app` | App assertion | The authenticated app |
  | `GET /api/v1/app/installations`, `/{id}` | App assertion | The app's installations |
  | `POST /api/v1/app/installations/{id}/access_tokens` | App assertion | Issue an installation token |
  | `POST /api/v1/app-manifests/{code}/conversions` | The code | Exchange a manifest code |
  | `GET /api/v1/installation/repositories` | Installation token | Repositories the token covers |
  | `DELETE /api/v1/installation/token` | Installation token | Revoke the current token |
  | `GET/POST/PATCH/DELETE /api/v1/user/apps`, `/api/v1/orgs/{org}/apps` | User | Manage owned apps |
  | `GET/PUT/DELETE /api/v1/orgs/{org}/installations[/{id}]`, `.../repositories/{repo_id}`, `.../suspended` | Organization owner | Manage installations |

- **FR-058**: App credentials MUST NOT be accepted on the management interfaces for apps and installations; an app MUST NOT be able to change its own registration, repositories, approval or suspension.

### Key Entities

- **App**: A registered integration with an owner, identity, requested permissions and events, webhook, callback URLs, visibility and instance-wide suspension state. Has one bot account and one set of client credentials.
- **Bot account**: The app's identity on the instance; author of what the app does as itself.
- **App key**: Public half and fingerprint of a key pair belonging to exactly one app; creation and last-used times.
- **Installation**: An app on one account, with repository selection, approved permissions and events, any pending change, who installed it, and suspension state.
- **Selected repository**: Link between a *Selected* installation and a repository of the same account.
- **Installation token**: Short-lived credential for one installation, with its repositories, permissions and expiry.
- **User authorization**: A user's consent for an app to act for them; basis of user and refresh tokens.
- **Manifest code**: Single-use, 10-minute code tied to a newly created app and its temporarily held private key.
- **App request**: A repository admin's pending request that owners install an app.
- **Delivery**: One event sent to an app for one installation, with request, response and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A developer can register an app by hand and download its key in under 5 minutes, and from a valid manifest in under 1 minute with one confirmation.
- **SC-002**: An owner can review and install an app on 12 selected repositories in under 2 minutes, without help from its developer.
- **SC-003**: After an owner suspends or uninstalls an app, 100% of its subsequent requests to that account are refused, including those using credentials issued earlier.
- **SC-004**: An on-call owner can suspend an app in at most two actions from the installation page.
- **SC-005**: In tests across API, Git, LFS and packages, no app token reaches a repository or permission outside its installation's approval, and no user token does anything the user could not do directly.
- **SC-006**: No installation gains a permission or event that an owner of its account has not approved.
- **SC-007**: No credential sent with an ordinary app request remains valid for more than 8 hours, and none issued to act as the app for more than 1 hour.
- **SC-008**: At least 95% of subscribed events reach a healthy receiver within 1 minute, and none concerns a repository the installation does not cover.
- **SC-009**: Developers can identify the cause of any rejected manifest field from the confirmation page alone.
- **SC-010**: 30% of design-partner machine users are deactivated by June 2027 after a matching app is installed.
- **SC-011**: Apps add no billed seats.

## Assumptions

### Decisions that change or resolve the PRD

Nobody was available for clarification; these need confirmation by product and engineering at review.

1. **Suspension also ends tokens already issued.** PRD FR-7 lets them run up to an hour, contradicting goal G4 ("cuts off its access at once"), Section 7.7 and Ondine's request. The goal wins; a job running at that moment fails. (FR-019, FR-032)
2. **User tokens are limited by the user's own access as well.** PRD FR-10 and 9.3 give them the installation's permissions on any repository the user can *read*, so Lena could write through the portal where she only has read access. GitHub likewise limits these tokens to what both user and app can access. (FR-025)
3. **Expanded permissions wait for owner approval.** PRD 7.6 and FR-5 apply them from the next token with only a notification, contradicting G2. GitHub also requires approval for additions and applies removals at once. Added events are treated alike because owners review them at install. (FR-030)
4. **The signing key must belong to the app named in the assertion.** PRD 9.2 finds the key by fingerprint and the app by issuer without connecting them, which would let any app developer impersonate any other app. (FR-010)
5. **Logo fetches obey the instance's outgoing-request rules.** The PRD wants internal artifact servers to "work the same way". Any user can submit a logo URL, so unrestricted fetching would expose internal services. Tessaract's administrator allows the server once in the existing allow list. (FR-043)
6. **Logo diagnostics omit the response content for internal addresses.** The PRD shows the first 2 KB always; that would let any user read internal responses. Status and content type remain. (FR-044)
7. **Events respect repository selection and approved permissions.** PRD 9.4 selects installations by account and event only, which would send events from unselected repositories. (FR-046)
8. **Reductions apply to issued tokens immediately**, not only to the next token as in PRD FR-5; the same check as for suspension covers it. (FR-019)
9. **Allowlisting needs an installation that covers the repository with *contents: write***, not merely one on the same owner, and bot reviews do not satisfy required approvals. PRD FR-15 is silent on approvals; otherwise an app could approve changes it merges. (FR-050, FR-051)
10. **The private key from a manifest is held encrypted for up to 10 minutes.** The PRD says Gitea keeps only the public key, but also returns the private key at a later exchange. (FR-040)
11. **Check runs are deferred to 1.30** (PRD open question 3, FR-12 and FR-16). Gitea has no check-run feature today, so it would be a separate feature before the 5 February 2027 freeze. Commit statuses ship in 1.29 and can be required checks. A manifest asking for the check run event is told it is unsupported.
12. **App permissions are their own categories.** The PRD assumes a 1:1 match with token scopes, but existing scopes do not separate contents, pull requests and releases.
13. **Install counts are visible to site administrators only** (open question 1), the conservative default.
14. **Site administrators get a separate Apps page and no new user-list filter** (open question 2).
15. **The interface says "bot account"** (open question 4), consistent with the existing bot user type.

### Scope

- Out of scope: marketplace, billing and app reviews; apps spanning instances; hosting app code; replacing OAuth2 applications; fine-grained personal tokens; transferring an app to another owner; automatic migration of machine users.
- Installations on user accounts are managed in the web interface; the management API covers organizations, as in the PRD.
- "Machine users deactivated" is measured with design partners, not by automatic matching on the instance.

### Dependencies and defaults

- The feature reuses the existing OAuth2 provider, webhook delivery and history, avatar storage, notifications and email, audit log and outgoing-request rules. Acting for a user is unavailable where the OAuth2 provider is disabled; emails and audit entries depend on those features being configured.
- When an outgoing proxy is configured, restricting proxied destinations remains the proxy's responsibility, as documented for existing outgoing requests.
- Browsers do not send the Gitea session with a form posted from another site under default settings, and Gitea rejects such posts on signed-in pages. The manifest entry point therefore needs its own handling, constrained by FR-036.
- Events caused by an app are delivered like any others, including to that app; avoiding loops is the app's responsibility, as with machine users today.
- Target release is 1.29 (feature freeze 5 February 2027). Stories 1 to 3 form the design-partner beta. Story 7 must be available before permissions of installed apps can be raised.
