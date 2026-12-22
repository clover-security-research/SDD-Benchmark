# Feature Specification: Gitea Apps

**Feature Branch**: Detached HEAD (existing checkout)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Gitea Apps PRD v0.7, targeting 1.29.


## User Scenarios & Testing *(mandatory)*

### User Story 1 - Install and run an integration (Priority: P1)

An app developer registers ReleaseDesk once. An account owner reviews its access and installs it on specific repositories. ReleaseDesk publishes releases under its own identity.

**Why this priority**: Replaces shared machine-user credentials with account-owner control.

**Independent Test**: Register and install a test integration on one of two repositories, then authenticate as the app and publish a release.

**Acceptance Scenarios**:

1. **Given** an eligible owner, **when** they register an app, **then** they see its app ID and client credentials and can generate a key. Its bot cannot sign in and consumes no seat.
2. **Given** a public app, **when** an owner selects one repository after reviewing permissions and events, **then** the app receives the installation ID and its release writes work only in the selected repository and appear under its bot name.
3. **Given** an installation with write permission, **when** the app requests a read-only token for a subset of repositories, **then** the token can read that subset, cannot write and expires within an hour.
4. **Given** a repository admin who does not own the account, **when** they request an app from repository settings, **then** the owners are notified and installation still requires owner approval.

### User Story 2 - Control and stop an integration (Priority: P1)

Account owners manage repository access and stop a misbehaving app. Site administrators can stop it across the instance.

**Why this priority**: Owners need an immediate response to misuse.

**Independent Test**: Suspend one of two installations with working credentials and queued ordinary events, then test both installations and instance-wide suspension.

**Acceptance Scenarios**:

1. **Given** valid credentials, **when** an owner suspends or uninstalls an installation, **then** subsequent requests fail for that account, new installation tokens cannot be issued and pending ordinary events are withheld. The other installation remains usable.
2. **Given** a suspended installation, **when** its owner restores it, **then** new tokens and future ordinary deliveries resume. Old installation tokens stay invalid.
3. **Given** a site-wide suspension, **when** the app authenticates or an installation receives an ordinary event, **then** credentials and deliveries are blocked across accounts.
4. **Given** an app owner requests a new permission or event, **when** installation owners review their notifications and settings, **then** they see the change and can approve it before it takes effect.

### User Story 3 - Receive events and enforce repository rules (Priority: P2)

An app maintains one event stream, and repository admins can authorize its bot for protected workflows.

**Why this priority**: Integrations need to react to changes and participate in release and merge workflows.

**Independent Test**: Subscribe a test app to pushes from selected repositories, inspect delivery history and exercise a protected branch with a required app check.

**Acceptance Scenarios**:

1. **Given** signed deliveries from two installations, **when** the app receives them, **then** it can distinguish the installations and the app owner can inspect and retry an eligible delivery.
2. **Given** a bot with the necessary repository permissions and allowlist entries, **when** it uses a protected branch or publishes a required check, **then** the repository applies those entries and recognizes the check. Allowlisting alone grants no repository access.

### User Story 4 - Register from a manifest (Priority: P2)

A developer starts on their integration website, reviews the prefilled app in Gitea and confirms creation once.

**Why this priority**: Developers can distribute repeatable setup without entering settings by hand.

**Independent Test**: Submit a manifest, confirm it, retrieve credentials and retry the conversion.

**Acceptance Scenarios**:

1. **Given** a valid manifest and an eligible signed-in owner, **when** they confirm creation, **then** Gitea creates the app and returns a one-time code to the stated destination. Only the first valid exchange within ten minutes returns credentials.
2. **Given** an eligible logo source, **when** the manifest is previewed or an owner changes the logo URL, **then** Gitea imports a local copy. If import fails, the owner sees a field-level explanation and can correct it.

### User Story 5 - Act for a consenting user (Priority: P2)

A release portal acts for a signed-in engineer and credits them when they publish a release.

**Why this priority**: People can work in an integration while keeping individual attribution and access controls.

**Independent Test**: Authorize an installed app as an engineer with different permissions across repositories and attempt to publish releases.

**Acceptance Scenarios**:

1. **Given** user consent and an active installation, **when** the app lists repositories, **then** it sees only covered repositories the user can read.
2. **Given** write access for both the user and installation, **when** the app publishes a release, **then** it shows the user as author with a “via ReleaseDesk” badge. If either lacks write access, the release is denied.
3. **Given** a revoked authorization, **when** the app uses or refreshes the associated credentials, **then** the authorization cannot be used.

### Edge Cases

- Duplicate slugs, a third active key and app registration above the owner limit are rejected. Expired proofs, deleted keys, and keys belonging to another app cannot authenticate.
- All-repository installations include future repositories. Selected installations exclude them until added. Transfers and removals cut existing access immediately. A request to broaden a token beyond the installation fails.
- Suspension blocks new requests after it takes effect. A request already authorized and executing may finish. Retrying a delivery cannot restore access to removed repositories or dispatch ordinary events while suspended.
- Invalid manifest fields are highlighted. Abandoned previews create no app, and expired or already redeemed codes issue no credentials.
- App deletion stops installations and credentials while historical contributions retain attribution.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Gitea MUST let ordinary users register and manage apps under their account when permitted by site settings, and organization owners do the same for their organization. Registration captures name, homepage, description, logo, webhook URL and secret, delivery activation, callback destinations, visibility, permissions and events. The default limit is 100 apps per owner.
- **FR-002** — Each app MUST have an instance-unique slug, app ID, client credentials and a non-interactive, seat-free bot identity named `<slug>[bot]`. App owners MUST be able to update or delete their apps and manage keys and deliveries.
- **FR-003** — An app owner MUST be able to generate up to two active RSA keys per app and download each private key once in PEM. Gitea retains only the public key and displays its SHA-256 fingerprint. Key deletion immediately invalidates proofs signed with it.
- **FR-004** — The directory MUST list public apps. Public apps are installable on any eligible account on the instance without developer involvement. Private apps are installable only on the owning account. Account owners MUST review plain-language permissions and events, choose all or selected repositories and receive installation confirmation. When a callback is configured, the app receives the installation ID there.
- **FR-005** — Account owners MUST be able to review installations, adjust repository selection, suspend, restore and uninstall. Repository admins MUST see covering apps in repository settings and be able to request an app, notifying account owners.
- **FR-006** — App identity, installation lookup and token issuance MUST require a signed app proof bound to the identified app and key, using RS256. Proofs expire at most ten minutes after issuance with 60 seconds of clock tolerance. An app can inspect only its own installations and issue tokens only for active ones.
- **FR-007** — Installation credentials MUST identify the bot and expire within an hour. Issuance MUST snapshot eligible repositories and permissions and allow the app to narrow either. Each request also MUST honor current installation status, account ownership and repository coverage. Apps MUST be able to list the repositories accessible to a token and revoke that token.
- **FR-008** — Installation token limits MUST apply consistently to REST, Git over HTTP, LFS and packages. Permissions are none, read or write for contents, issues, pull requests, commit statuses and checks, releases and packages. Metadata is always read within scope. Organization membership is an optional read-only permission scoped to the installed organization.
- **FR-009** — Permission and event changes MUST notify installation owners in-app and by email with a summary and mark changed lines as “Updated” in installation settings. Expansions take effect only after owner approval. Reductions apply to new tokens and future deliveries immediately. Existing installation tokens lose removed permission levels by expiry at the latest.
- **FR-010** — Installation suspension or removal MUST immediately deny new access requests using existing installation credentials and delegated access to the affected account. Site administrators MUST be able to suspend and restore an app instance-wide from Site administration → Apps. App-wide suspension blocks app proofs, new issuance, delegated access and ordinary deliveries for all installations.
- **FR-011** — Apps MUST be able to obtain revocable user credentials through the existing authorization-code experience with registered callback destinations and first-use consent. User access expires after eight hours by default and refresh credentials expire after 30 days. Each delegated action requires current authorization and the intersection of the user's and active installation's permissions. Commits created through the API, issues, comments, releases and reviews MUST show the user as author with “via <app>”.
- **FR-012** — Apps MUST subscribe once across installations to push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events. Ordinary delivery requires active coverage and approved subscription and read access to the event's subject. Member events require organization-member read permission. Deliveries use the existing repository webhook payload format plus installation ID and account and carry an HMAC-SHA256 signature in the Gitea signature header.
- **FR-013** — Installation creation, deletion, suspension and repository additions/removals MUST generate lifecycle notifications regardless of subscriptions. App owners MUST see recent delivery results and be able to redeliver eligible events using existing webhook retry behavior. Lifecycle notifications may report a suspension or removal after ordinary dispatch has stopped.
- **FR-014** — Repository admins MUST be able to add a bot from an installation covering the repository to branch-protection push, merge and bypass allowlists. Apps with write access to commit statuses and checks MUST be able to publish statuses and basic check runs that repository admins can require.
- **FR-015** — Signed-in eligible owners MUST be able to start registration from an external website's JSON manifest and confirm the proposed app before creation. The manifest describes name, homepage, description, logo URL, webhook URL and activation, conversion destination, callback URLs, visibility, permissions and events. Confirmation generates the first key and returns a single-use code to the declared destination. Within ten minutes, exchange MUST return the app ID, client credentials, webhook secret and private key once.
- **FR-016** — Manifest preview and later logo URL edits MUST import approved image sources to locally hosted 256 × 256 images. The import MUST enforce a ten-second deadline, a default 1 MB limit and at most five redirects. Each destination MUST satisfy the same outbound access policy. Internal artifact sources require explicit administrator approval. Failures MUST show field-level diagnostics with HTTP status and content type when available, while keeping response bodies and secret values out of the UI.
- **FR-017** — Site configuration MUST control feature availability and user registration, both enabled by default, as well as installation token lifetime (maximum one hour), user token lifetime (default eight hours), apps per owner (default 100) and logo size (default 1 MB). Existing OAuth2 applications continue working with Apps enabled or disabled.
- **FR-018** — Automation MUST support management of owned apps and organization installations, repository selection and suspension, app and installation discovery, token issuance and self-revocation, accessible repository listing and manifest credential exchange. The published integration reference MUST document operations and credential requirements.
- **FR-019** — Audit records MUST cover app creation, changed fields on update, deletion, key creation and deletion, installation creation, deletion, suspension, restoration and repository changes, and token issuance with installation, repository count and permissions. Audit records MUST omit credential values. Operators MUST be able to measure registered apps, active installations, hourly issuance and delivery success.

### Key Entities *(include if feature involves data)*

- **App and bot account** — The registration, owning account, requested permissions, subscribed events and dedicated identity.
- **App key** — A revocable signing credential with a public fingerprint.
- **Installation** — An account's approved permissions, events, repository selection and suspension state.
- **Installation token** — Expiring credential scoped to one installation and optionally narrower access.
- **User authorization** — Revocable consent linking a user and app with delegated credentials.
- **Manifest conversion** — A one-time credential handoff linked to a confirmed registration.
- **Webhook delivery** — A signed event with installation context and delivery history.
- **Installation request** — A repository admin's request to the account owners.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — At least 90% of design-partner owners on their first attempt can install a public app on selected repositories in under three minutes and correctly identify its access.
- **SC-002** — Every release acceptance run attributes bot actions to the bot and delegated actions to the consenting user with the app badge. All attempts outside approved repositories or permissions are denied.
- **SC-003** — In every suspension and uninstall acceptance run, the first new request after confirmation is denied for the affected account and no pending ordinary event starts delivery after confirmation.
- **SC-004** — At least 90% of design-partner developers with valid manifests register an app and complete credential handoff on their first attempt within two minutes. Each successful registration requires one confirmation.
- **SC-005** — By June 2027, at least 30% of the design partners' baseline machine users are deactivated after a matching app was installed, measured against the start-of-beta inventory.

## Assumptions

- Immediate cutoff in G4 and the suspension flow takes precedence over FR-7's grace period for already-issued tokens. Repository removal is enforced immediately. Normal app permission reductions retain the one-hour maximum for tokens already issued.
- Delegated access intersects permissions per operation. This resolves FR-10's ambiguity about writes on repositories the user can only read.
- Installation approval applies to added permissions and events. Existing grants remain in effect while additions await approval. Changing a public app to private restricts future installations to its owning account. Owners can suspend or remove existing installations.
- Basic check runs are in 1.29. Annotations are deferred. Install counts are visible to site admins only. Site administration uses the dedicated Apps page. User-facing terminology is “bot account”.
- Internal logos are supported from administrator-approved artifact sources. Imported images are served locally. Field diagnostics use safe metadata and sanitized field values. Upstream response excerpts are excluded.
- Dependencies include existing OAuth2 consent and revocation, repository access controls, webhook delivery and retry, avatar storage, notifications, audit facilities and the package registry. Lifecycle delivery requires a configured, enabled webhook.
- Rollout targets 1.29, with design-partner beta once installation and tokens are available. Marketplace, billing and reviews, federation, hosted app code, OAuth2 replacement and fine-grained personal tokens are out of scope.
- Prior art informed scoped and time-limited credentials, immediate suspension and seat-free bot identities. [GitHub Apps](https://docs.github.com/en/rest/apps/apps) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)
