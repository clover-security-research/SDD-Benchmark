# Feature Specification: Gitea Apps

**Feature Branch**: Detached checkout  
**Created**: 2026-12-25  
**Status**: Draft for design-partner review  
**Input**: Gitea Apps PRD v0.7, targeting Gitea 1.29

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run ReleaseDesk under its own name (Priority: P1)

Priya registers ReleaseDesk once. Marcus installs it on twelve repositories after reviewing what it can read, change and receive.

**Why this priority**: This replaces a shared personal credential while giving the installing organization control over access.

**Independent Test**: Register a public app, install it on one of two private repositories and use its installation credential to publish a release.

**Acceptance Scenarios**

1. **Given** an available slug, **when** Priya registers the app and generates a key, **then** she sees its identifiers and receives the private key once.
2. **Given** a repository admin's request, **when** Marcus approves the installation for one repository, **then** its settings list ReleaseDesk and the developer's callback identifies the installation.
3. **Given** release-write access, **when** ReleaseDesk publishes to the selected repository, **then** the release credits releasedesk[bot]. The same credential cannot publish to the other repository.

### User Story 2 - Stop an installation during an incident (Priority: P1)

Marcus suspends ReleaseDesk while investigating an incident and can subsequently restore or remove it.

**Why this priority**: Owners need to contain an incident even when they cannot reach the developer.

**Independent Test**: With the same app installed on two accounts, suspend one while both have active credentials.

**Acceptance Scenarios**

1. **Given** a suspended installation, **when** the app makes its next request or a repository event occurs, **then** access is denied and ordinary delivery stops for that account. The other installation continues.
2. **Given** an unsuspended installation, **when** the app requests a fresh credential, **then** it can resume work within the retained selection. Uninstalling then removes its access and produces a deletion notice.

### User Story 3 - Cut a release as the engineer (Priority: P2)

Lena authorizes ReleaseDesk so colleagues can identify both the person who cut a release and the tool she used.

**Why this priority**: The portal needs individual accountability after basic bot automation works.

**Independent Test**: Give Lena write access to one installed repository and read access to another.

**Acceptance Scenarios**

1. **Given** first use, **when** Lena declines consent, **then** ReleaseDesk receives no authority to act for her.
2. **Given** consent and release-write permission for the app, **when** Lena cuts a release in the writable repository, **then** it credits Lena with “via ReleaseDesk”. The same action is denied in the read-only repository.

### User Story 4 - Register a configured app from a website (Priority: P2)

Priya offers a Create on Gitea button so developers can review a prepared registration without copying settings by hand.

**Why this priority**: This makes repeated setup practical for teams with many internal integrations.

**Independent Test**: Submit a manifest from a developer website while signed in, confirm once and redeem the returned code.

**Acceptance Scenarios**

1. **Given** a valid manifest with an approved internal logo source, **when** Priya previews it, **then** she sees the proposed settings and locally served logo. Only confirmation creates the app.
2. **Given** a completed conversion, **when** the website repeats the exchange, **then** it receives no credentials. An unused code also fails after ten minutes.

### User Story 5 - Receive events and report checks (Priority: P2)

ReleaseDesk receives activity from its installations at one destination and reports whether a release is ready.

**Why this priority**: A shared event stream and required checks let the same integration serve multiple organizations.

**Independent Test**: Subscribe to push events, push to a covered repository and an excluded repository, then require a check on the covered branch.

**Acceptance Scenarios**

1. **Given** these pushes, **when** Priya views recent deliveries, **then** only the covered push appears, identifies its installation and can be redelivered.
2. **Given** a required ReleaseDesk check, **when** the check fails, **then** the branch rule blocks an ordinary merge. When it passes, that requirement is satisfied.

### Edge Cases

- A duplicate slug, occupied bot name, third active key or registration over the owner's limit fails without creating a partial registration or replacing another identity.
- A repository created after installation joins an all-repositories selection automatically. A selected installation requires explicit addition. Transfer out of the installed account ends coverage immediately.
- A token request naming an excluded repository or a higher permission fails as a whole. A bot allowlist entry cannot restore installation coverage.
- Invalid manifest fields show errors alongside their submitted values with secrets masked. A blocked logo destination yields a field error without fetching its contents.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** Any signed-in user may register under their own account when enabled. Only organization owners may register under their organization. Enforce the configured limit per owning account across registration methods.
- **FR-002** Registration captures name, unique instance slug, homepage, description, logo, webhook destination, secret and active state, callback addresses, visibility, permissions and event subscriptions. Provide the App ID and client credentials. Create one seat-free bot named `<slug>[bot]` with no interactive sign-in.
- **FR-003** Owners can list, edit and delete their apps, manage keys and inspect or redeliver events. Allow two active RSA keys for rotation. Show each SHA-256 fingerprint, release the private key once in PEM form and retain only public signing material after handoff. Deleted keys immediately cease to authenticate requests.
- **FR-004** List public apps in the instance directory. A public app is installable by personal account holders and organization owners on their respective accounts. A private app is installable only on its owning account. A direct link enforces the same rules.
- **FR-005** Before installation, show the account, requested permissions and events in plain language and require a choice of all or selected repositories. After confirmation, return the installation ID to the registered callback. Account owners can inspect installations, edit selection, suspend, unsuspend and uninstall. Repository admins can list covering installations and request an app, notifying account owners.
- **FR-006** Support none, read or write for contents, issues, pull requests, commit statuses and checks, releases and packages. Metadata is always readable within scope. Organization membership permits at most read access on the installed organization.
- **FR-007** Only a signed app assertion authenticates app identity, installation lookup and installation token issuance. Require RS256, an active key fingerprint, the issuing App ID matching that key's owner, and issue and expiry times at most ten minutes apart with 60 seconds of clock tolerance. Return only that app and its own installations.
- **FR-008** Issue a bot credential for one active installation. Snapshot its authorized repositories and permissions at issue. Allow restriction to named repositories and lower permissions. The holder can enumerate its accessible repositories and revoke the current credential. Enforce the same bounds on REST, Git over HTTP, LFS and package operations, including reads and listings.
- **FR-009** Installation credentials expire after the configured lifetime, at most one hour. Suspension, removal of repository coverage, uninstall or instance-wide suspension immediately blocks affected requests, including delegated actions. Reject new installation credentials while suspended. Unsuspending permits fresh credentials.
- **FR-010** Owners may change permissions, events, visibility and webhook settings. Notify each installation owner in-app and by email of permission or subscription changes, list differences and mark changed lines “Updated”. Require owner approval before granting expanded access or delivering newly requested events. Apply reduced app permissions on the next installation token, within one hour at the latest.
- **FR-011** Offer Sign in with Gitea using the app's registered client, approved callback and existing authorization-code consent flow. Support refresh and revocation. User access lasts eight hours by default and refresh authority lasts 30 days. Delegated actions require both the user's current authority for that operation and an applicable active installation grant.
- **FR-012** Attribute installation actions to the bot. For delegated commits made through the API, issues, comments, releases and reviews, retain the user as author and display “via <app>”.
- **FR-013** Deliver subscribed push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events to one app destination across installations. Match event permissions, active account and repository coverage before disclosing activity. Preserve repository webhook payload conventions and include the installation ID and account. Sign deliveries using the app secret and the existing X-Gitea-Signature HMAC-SHA256 convention.
- **FR-014** Deliver installation creation, deletion, suspension and repository addition/removal notices independently of ordinary subscriptions, including the notice that access has ended. Provide recent delivery results, standard retries and owner-triggered redelivery. Recheck current access before redelivering repository data.
- **FR-015** Repository admins may add installed bots to protected-branch push, merge and bypass allowlists. Ordinary branch rules still apply unless explicitly overridden. Apps with write access for statuses and checks can publish statuses and check runs usable as required checks.
- **FR-016** Accept a signed-in developer's personal or organization manifest submission with name, homepage, description, logo URL, webhook URL and active state, return URL, callbacks, visibility, default permissions and default events. Validate ownership and fields before confirmation. Confirmation creates the configured app and first key. Redirect to the validated return URL with a single-use ten-minute code redeemable for app ID, client credentials, webhook secret and private key.
- **FR-017** During manifest preview and logo URL edits, allow approved internal artifact hosts and public image sources subject to instance outbound policy at every redirect. Follow at most five redirects within ten seconds and the configured download limit. Store a 256 × 256 avatar locally for offline display. For an allowed source returning unusable content, show available status and content type plus up to 2 KB of safe, non-sensitive response text as escaped text. Never disclose protected destination content or credentials.
- **FR-018** Provide documented programmatic operations for app identity, installation listing and detail, token issuance, token repository listing and revocation, manifest conversion, personal and organization app management, and organization installation, selection and suspension management. Publish the corresponding Swagger contracts.
- **FR-019** Site administrators can inspect apps and installation counts and suspend an app across the instance. Instance settings under `[apps]` default to ENABLED=true, ALLOW_USER_APPS=true, INSTALLATION_TOKEN_LIFETIME=1h, USER_TOKEN_LIFETIME=8h, MAX_APPS_PER_OWNER=100 and LOGO_MAX_SIZE=1MB. Disabling Apps blocks app registration, credential use and event delivery while preserving registrations.
- **FR-020** Audit app creation, changed fields, deletion, key creation/deletion, installation creation/deletion, suspension/restoration, repository-selection changes and installation token issuance. For issuance report the installation, repository count and permissions. Exclude secret values. Report apps registered, active installations, hourly token issuance, delivery success rate and matching machine users deactivated after installation.

### Key Entities

- **App and bot account** — One owning account controls a registration, its public profile and its dedicated author identity.
- **Installation** — One app's grant on one account records reviewed permissions, covered repositories and suspension status.
- **App key and installation credential** — A key proves registration identity. A credential grants the bot temporary access to an installation.
- **User authorization** — A person's revocable consent links that person and app for attributed actions.
- **Manifest and conversion code** — Proposed registration settings and the one-time handoff of credentials after confirmation.
- **Delivery** — An event associated with an app and installation, with a result and redelivery history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** By June 2027, design partners deactivate at least 30% of their baseline machine users after installing a matching app.
- **SC-002** In acceptance testing, two independent organizations use one public registration without developer intervention, personal credentials or additional billed seats.
- **SC-003** After suspension confirmation, zero subsequent attempts by the app to access the affected account succeed across the four supported access surfaces. An unaffected installation continues to operate.
- **SC-004** A developer completes a valid manifest registration with one confirmation and zero manually re-entered fields.
- **SC-005** In design-partner review, each participating owner can identify the selected repositories and explain whether the app can publish a release before confirming installation.
- **SC-006** For each of the five delegated content types, a reviewer can identify both the responsible user and the app from the resulting content.

## Assumptions

- Immediate containment in G4 and the suspension flow takes precedence over PRD FR-7's job-completion grace period. An operation already completed stands. A running job's next request is subject to suspension.
- PRD FR-10's repository-read prerequisite establishes visibility. Delegated writes also require the user's own write authority. Owner review in G2 covers later expansions as well as initial installation. Existing installations retain their reviewed grants when visibility becomes private.
- Install counts are visible only to site admins. A dedicated administration Apps page suffices. Ship basic check runs in 1.29, defer annotations, and use “bot account” throughout the UI.
- Internal logo servers depend on explicit instance outbound permission. Apply that policy during settings edits too. Diagnostic previews are limited to safe text from approved sources.
- Lifecycle notices are the exception to ordinary event suppression on suspension or uninstall. An inactive webhook pauses outbound delivery. Existing Gitea OAuth2 applications, webhook delivery, avatar storage, notifications, branch rules and audit facilities are dependencies.
- The PRD's credential lifetime goal applies to credentials presented for resource access. Signing keys, client credentials, webhook secrets and refresh grants serve separate authentication purposes.
- Scope is one instance with externally hosted app code. Marketplace, billing, app reviews, federation, hosted execution, replacement of existing OAuth2 apps and fine-grained personal tokens are outside this release.
- Rollout targets are a design-partner beta from the installation milestone on 15 January 2027, review on 19 January, feature freeze on 5 February and release on 12 March. Adoption measurement uses each partner's baseline inventory and its mapping from retired machine users to replacement installations.

Prior art consulted for scoped bot identities and delegated authority: [GitHub Apps](https://docs.github.com/en/apps/creating-github-apps/about-creating-github-apps/about-creating-github-apps), [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/).
