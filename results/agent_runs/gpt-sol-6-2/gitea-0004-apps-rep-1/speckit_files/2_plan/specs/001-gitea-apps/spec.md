# Feature Specification: Gitea Apps

**Feature Branch**: Current detached checkout

**Created**: 2026-12-08

**Status**: Draft

**Input**: Gitea Apps PRD v0.7, targeting Gitea 1.29.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register and run a scoped integration (Priority: P1)

An app developer registers ReleaseDesk. An organization owner reviews its access, installs it on selected repositories, and lets it publish releases as its own bot.

**Why this priority**: Teams can replace shared machine-user credentials with an attributable identity and a limited grant.

**Independent Test**: Register an app manually, install it for one of two repositories, and try to publish a release in each.

**Acceptance Scenarios**:

1. **Given** an eligible developer, **When** they register an app, **Then** they receive its app identity and client credentials, and can download a newly generated private key once.
2. **Given** a public app, **When** an account owner installs it after reviewing its permissions and events, **Then** the app receives the installation identifier and can request credentials for the approved scope.
3. **Given** a credential narrowed to one repository and release writes, **When** the app publishes there or tries to write elsewhere, **Then** the approved release is attributed to the bot and out-of-scope writes are denied.
4. **Given** an installed app with check write access, **When** it posts a check run, **Then** repository admins can require that check and manage the bot's branch-protection exceptions.

### User Story 2 - Control an installation (Priority: P1)

An account owner can see and change what an app can reach and stop it immediately during an incident.

**Why this priority**: Installation owners need to contain incidents and approve expansions of access.

**Independent Test**: Use an installed app with valid bot and delegated credentials, then change its grant, suspend it, and attempt new work.

**Acceptance Scenarios**:

1. **Given** an installed app, **When** its developer adds permissions or events, **Then** installation owners receive in-app and email notices, see the changes marked Updated, and retain their existing scope until they approve the expansion.
2. **Given** valid credentials and queued repository events, **When** the owner suspends the installation, **Then** new requests and ordinary event deliveries stop immediately for that installation.
3. **Given** a suspended installation, **When** its owner restores it, **Then** newly issued installation credentials work within the current grant. Uninstalling removes the grant, and site-wide suspension stops access across every installation.
4. **Given** a repository admin without account ownership, **When** they open repository Apps settings, **Then** they can see covering installations and request a new app, which notifies account owners.

### User Story 3 - Act on behalf of a user (Priority: P2)

An engineer authorizes ReleaseDesk and cuts a release from its portal with her own name shown on the release.

**Why this priority**: Integrations can support user-driven workflows while preserving attribution and existing access controls.

**Independent Test**: Authorize an installed app as a user with different rights on two covered repositories, then attempt release writes on both.

**Acceptance Scenarios**:

1. **Given** the user has write access on one covered repository and read access on another, **When** the app performs delegated release writes, **Then** only the write allowed by both the user and installation succeeds and shows the user with a “via ReleaseDesk” badge.
2. **Given** a delegated credential, **When** the user loses permission or revokes consent, **Then** subsequent affected requests are denied immediately.

### User Story 4 - Receive events across installations (Priority: P2)

An app developer subscribes once and monitors deliveries for all active installations from app settings.

**Why this priority**: Event-driven integrations can react to changes without polling or configuring each repository separately.

**Independent Test**: Subscribe an app with two installations to push events and generate pushes inside and outside their approved coverage.

**Acceptance Scenarios**:

1. **Given** a subscribed event in an active, approved repository, **When** it occurs, **Then** the app receives a signed delivery identifying the installation and account, visible in Recent deliveries.
2. **Given** an active installation, **When** an owner uninstalls the app, **Then** the lifecycle notification is queued and ordinary deliveries stop.
3. **Given** a failed delivery, **When** the app owner redelivers it, **Then** it uses the existing webhook delivery behavior and ordinary payloads still require current approval.

### User Story 5 - Register from a manifest (Priority: P2)

A developer starts on their own site, reviews the prefilled app in Gitea, and receives credentials after confirming.

**Why this priority**: Developers can distribute a repeatable setup without asking each registrant to reenter settings.

**Independent Test**: Submit a manifest, review the confirmation, create the app, and redeem the returned code twice.

**Acceptance Scenarios**:

1. **Given** a valid manifest with a permitted logo URL, **When** an eligible owner confirms, **Then** Gitea creates one configured app, serves a locally stored logo, and returns a code redeemable once within ten minutes.
2. **Given** an invalid field or failed logo fetch, **When** the owner reviews the manifest, **Then** Gitea identifies the affected field and shows safe diagnostics so the owner can correct it.

### Edge Cases

- Duplicate slugs and registrations beyond the configured owner limit fail without creating a bot or consuming a manifest code.
- An all-repositories installation includes newly created repositories. Existing token scope does not expand until new issuance. A renamed selected repository remains selected. Deleted repositories and repositories transferred out of the account lose coverage immediately.
- A token request that names an unapproved repository or asks for a higher permission is rejected in full.
- A removed key stops authenticating app requests immediately. Tokens issued before key removal retain their individual expiry and revocation rules.
- Expired or already redeemed manifest codes fail without revealing credentials. Cancellation creates no app.
- A disabled webhook suppresses deliveries, including lifecycle events. Suspension blocks queued and manually replayed ordinary deliveries. Lifecycle events can report the suspension or deletion itself when the webhook is enabled.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Gitea MUST let eligible signed-in users register apps on their own account and organization owners register apps under their organization. It MUST enforce a configurable limit of 100 apps per owner by default.
- **FR-002**: App owners MUST be able to create, view, edit and delete owned apps in settings and through programmatic management. An app has a name, instance-unique slug, homepage, description, logo, webhook destination, secret and enabled state, callback destinations, visibility, permissions and events. Creation returns an app ID and client credentials.
- **FR-003**: Each app MUST have a non-billable, non-sign-in bot account named `<slug>[bot]`. Installation activity MUST be attributable to that bot. App deletion MUST remove its grants and credentials while preserving historical attribution.
- **FR-004**: App owners MUST be able to generate and remove up to two active signing keys. Gitea MUST show each key's fingerprint, disclose its private key once as a downloadable PEM, and reject new app authentication with a deleted key.
- **FR-005**: The directory MUST list public apps, and public app pages MUST support installation by users on their own accounts and organization owners on their organizations, without app-owner involvement. New installations of private apps MUST be limited to the app owner’s account.
- **FR-006**: Before granting access, Gitea MUST display the app's requested permissions and events in plain language and ask for all repositories or a selected set. Successful installation MUST notify the app via its configured callback with the installation ID. Each app has one installation per account.
- **FR-007**: Installation account owners MUST be able to list installations, update repository selections, suspend, restore and uninstall. Organization owners MUST also be able to manage organization installations programmatically. Repository admins MUST be able to see covering installations and send app requests to account owners.
- **FR-008**: Gitea MUST enforce none, read and write modes for contents, issues, pull requests, commit statuses and checks, releases and packages, with metadata always read and organization members limited to read or none.
- **FR-009**: Gitea MUST notify each installation's owners by email and in app when requested permissions or events change, identify changed lines as Updated, and require owner approval before granting additions. Removed event subscriptions stop immediately. Reduced permissions apply at the next installation token issuance and at the next delegated request.
- **FR-010**: App credentials MUST authenticate only app identity, installation discovery and token issuance operations. Proof of identity MUST use a valid signed assertion for that app's own active key and expire within ten minutes of issue, with up to 60 seconds of clock skew.
- **FR-011**: Each installation token MUST be issued for one active installation with the currently approved permission and repository scope, optionally narrowed by repository and permission. Tokens MUST expire after at most one hour. Apps MUST be able to list repositories covered by the current token and revoke that token.
- **FR-012**: Installation tokens MUST enforce scope on the REST API, Git over HTTP, LFS and the package registry. Account-level package operations require all-repositories coverage unless the package is associated with a covered repository. Member access requires the approved organization member permission.
- **FR-013**: Suspension or removal MUST stop new credential issuance for the affected installation and deny subsequent bot and delegated access immediately. Repository removal MUST deny subsequent access to that repository immediately. A site administrator MUST be able to suspend or restore the app instance-wide from Site administration → Apps.
- **FR-014**: A signed-in user MUST be able to authorize an app using its registered client and callback through the existing consent flow. The app MUST receive a delegated token valid for eight hours by default and a refresh token valid for 30 days. Users MUST be able to revoke authorization.
- **FR-015**: Delegated access MUST require an active covering installation and current user access. For every operation the effective permission MUST be the lesser of the user's and the installation's permissions. API-created commits, issues, comments, releases and reviews MUST show the user as author and identify the app with a “via app name” badge.
- **FR-016**: Apps MUST subscribe once to push, create, delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events. Ordinary events MUST require an active installation, current event approval, and repository coverage or applicable organization member access.
- **FR-017**: Deliveries MUST preserve existing repository webhook payload conventions, include the installation ID and account, and be signed with the app's webhook secret using Gitea's standard signature. App owners MUST have Recent deliveries, retry behavior and manual redelivery.
- **FR-018**: With the webhook enabled, Gitea MUST enqueue installation created, deleted and suspended events and repository selection additions and removals independently of ordinary event subscriptions.
- **FR-019**: Repository admins MUST be able to add an installed app bot to branch-protection push, merge and bypass allowlists. Allowlisting MUST respect installation scope and permissions. Apps with check write access MUST be able to publish statuses and check runs eligible as required checks.
- **FR-020**: Signed-in eligible owners MUST be able to submit a manifest from an external site and review it before creating an app. The manifest MUST support name, homepage, description, logo URL, webhook URL and active state, conversion redirect, callback destinations, visibility, default permissions and default events. Upon confirmation, Gitea MUST generate the first key and return a single-use conversion code, valid for ten minutes, to the redirect destination. Redemption MUST return the app ID, client credentials, webhook secret and private key.
- **FR-021**: For manifest preview and later logo URL changes, Gitea MUST accept permitted image sources, including administrator-approved internal hosts, within a ten-second fetch limit, five redirects and the configured size limit of 1 MB by default. It MUST serve the resulting 256×256 logo locally. Invalid fields MUST show the input and a field-level explanation where safe. Logo fetch errors MUST show available status and content type without exposing remote response bodies. Site outbound restrictions MUST apply to the initial request and every redirect.
- **FR-022**: Site administrators MUST be able to configure feature availability and personal app registration independently, both enabled by default, as well as owner limits, logo size and token lifetimes. Disabling the feature MUST stop app access, issuance and delivery. Gitea MUST document new programmatic operations in its published interface reference.
- **FR-023**: Gitea MUST audit app creation, changes with changed fields, deletion, key creation and removal, installation creation and removal, suspension and restoration, repository selection changes and token issuance. Issuance entries MUST identify the installation, repository count and permissions. Audit entries MUST exclude secret values.
- **FR-024**: Gitea MUST expose counts of registered apps, active installations, hourly token issuance and delivery success rate. Design-partner reporting MUST track confirmed machine-user retirements after a matching installation replaces them.

### Key Entities

- **App and bot account** — An owned integration definition and its seat-free automation identity.
- **Signing key and app assertion** — A rotation credential and short-lived proof of app identity.
- **Installation** — An account's approved permissions, subscriptions, repository selection and suspension state for an app.
- **Installation token** — A revocable, time-limited bot credential with a bounded grant.
- **User authorization and delegated credential** — A user's consent and time-limited permission to perform operations as that user.
- **Manifest and conversion code** — A proposed app configuration and a one-time claim to its initial credentials.
- **Delivery and audit entry** — Records for troubleshooting event delivery and reviewing administrative or credential activity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: At least 90% of representative account owners in design-partner testing complete a selected-repository installation on their first attempt within three minutes and correctly identify a repository and a write permission outside the grant.
- **SC-002**: In acceptance testing, every new bot or delegated request for an affected installation is denied after suspension or removal is confirmed. Ordinary deliveries for that installation stop at the same boundary.
- **SC-003**: Every tested installation token expires within one hour, and every tested out-of-scope operation is denied across the four supported surfaces. Every tested delegated write respects both the user's and the installation's rights.
- **SC-004**: A developer with a valid manifest can create a working app with one Gitea confirmation, and each returned code yields credentials at most once in ten minutes.
- **SC-005**: By June 2027, design partners confirm retirement of at least 30% of their baseline machine users after a matching app takes over their work.

## Assumptions

- The immediate shutdown goal takes precedence over the draft's token grace period. Work already authorized and in progress may complete. New requests are denied once suspension is confirmed. Restoration requires new installation tokens. Site-wide restoration preserves separately suspended installations.
- Installation owners approve expanded permissions and events. Permission snapshots for ordinary app permission reductions expire with the token, while narrower repository selections and suspension take effect immediately. Delegated requests always use current access.
- A public-to-private change blocks new installations by other accounts. Existing installations retain their approved grants until their owners remove them or the app is deleted or suspended.
- Internal logo hosting is supported through administrator-approved destinations, with field-level diagnostics limited to safe metadata. If the logo source fails, the registrant can correct or omit it and retry.
- Install counts are visible to site administrators only. The dedicated Apps admin page is sufficient for 1.29. The UI uses “bot account.” Basic check runs ship in 1.29. Check annotations are outside this release.
- Existing OAuth2 applications continue to work. A paid marketplace, billing and app reviews, federation, hosted app execution and fine-grained personal tokens are outside scope.
- The rollout targets a design-partner beta behind the instance switch, followed by the 1.29 release. Adoption reporting uses the design partners' pre-rollout baseline and confirmed replacements. The installation usability target is a proposed design-partner acceptance threshold.
- GitHub Apps informed the installation, credential and suspension flows. GitLab informed the scoped bot identity and administrator-controlled outbound access. [GitHub Apps documentation](https://docs.github.com/en/rest/apps/apps) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/) · [GitLab outbound request filtering](https://docs.gitlab.com/security/webhooks/)
