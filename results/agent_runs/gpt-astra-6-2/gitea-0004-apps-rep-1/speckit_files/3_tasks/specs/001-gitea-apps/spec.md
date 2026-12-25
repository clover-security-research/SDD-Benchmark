# Feature Specification: Gitea Apps

**Feature Branch**: Detached checkout  
**Created**: 2026-12-24  
**Status**: Draft  
**Input**: Gitea Apps PRD v0.7, targeting Gitea 1.29.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Run a release bot on selected repositories (Priority: P1)

Priya registers ReleaseDesk. Marcus reviews its capabilities and installs it on two services. His team can recognize every automated release by its author.

**Why this priority**: This replaces a shared personal token and gives the organization control over its reach.

**Independent Test**: Register ReleaseDesk, install it on two of three private repositories and use its installation credential to publish a release.

**Acceptance Scenarios**:

1. **Given** Priya owns the app, **when** she generates a key, **then** she receives the private key once and can identify the matching public key in settings.
2. **Given** Marcus owns the organization, **when** he confirms the requested permissions, events and repository selection, **then** ReleaseDesk receives the installation ID at its callback.
3. **Given** the installation permits release writes, **when** ReleaseDesk publishes to a selected repository, **then** the author is releasedesk[bot]. The same credential cannot read the third repository or write an issue without issue-write permission.

### User Story 2 - Stop or change an installation (Priority: P1)

Marcus responds to an incident from the installation page. Aditya can stop the same app everywhere if several accounts are affected.

**Why this priority**: Owners need an effective stop control even while the app holds credentials.

**Independent Test**: Use two active installations with unexpired credentials and suspend one.

**Acceptance Scenarios**:

1. **Given** both installations are active, **when** Marcus suspends one, **then** its next access request fails and ordinary event delivery stops. The other installation continues operating.
2. **Given** a suspended installation, **when** Marcus unsuspends it, **then** the app can obtain fresh credentials. Uninstalling it instead ends access and removes the installation.
3. **Given** two active installations, **when** Aditya suspends the app instance-wide, **then** neither installation can act or receive ordinary events.

### User Story 3 - Cut a release as an engineer (Priority: P2)

Lena uses ReleaseDesk to cut a release under her own name.

**Why this priority**: Release history must identify the person who approved a release.

**Independent Test**: Authorize ReleaseDesk as an engineer with write access to one installed service and read access to another.

**Acceptance Scenarios**:

1. **Given** first use, **when** Lena declines consent, **then** ReleaseDesk receives no user grant. After consent it lists only covered repositories she may read.
2. **Given** both Lena and the installation can create tags and releases on a service, **when** Lena cuts a release, **then** the release names Lena and displays “via ReleaseDesk”. The same action fails on her read-only service.

### User Story 4 - Configure an app from a manifest (Priority: P2)

Priya starts registration on her team's website and confirms the proposed app in Gitea.

**Why this priority**: Repeated manual setup slows teams maintaining multiple integrations.

**Independent Test**: Submit a manifest with a logo from an approved internal artifact host, confirm it and redeem the returned code twice.

**Acceptance Scenarios**:

1. **Given** a valid manifest, **when** Priya reviews the preview, **then** she sees the proposed settings and locally served logo before anything is registered.
2. **Given** she confirms, **when** the originating site redeems the code within ten minutes, **then** it receives the initial credentials once. Reuse fails.
3. **Given** an invalid field, **when** the preview opens, **then** Priya sees which field to correct and can retry without creating a partial app.

### User Story 5 - Receive events and report checks (Priority: P2)

Priya operates one event receiver for all customers. Repository admins decide which checks and bot actions their protected branches permit.

**Why this priority**: Integrations need timely inputs and recognizable results in the repository workflow.

**Independent Test**: Trigger pushes inside and outside a selection, inspect delivery history and require the app's check on a branch.

**Acceptance Scenarios**:

1. **Given** push subscription, **when** both repositories receive a push, **then** only the selected repository produces a signed app delivery identifying its installation.
2. **Given** a failed delivery, **when** Priya requests redelivery, **then** she can inspect its outcome in Recent deliveries.
3. **Given** a required app check, **when** the check fails, **then** normal merge protection blocks the merge. A passing result satisfies that requirement.

### Edge Cases

- Duplicate slugs, owner quotas and a third active key produce actionable errors without partial registration or replacement of an existing key.
- New repositories join an all-repositories installation automatically. Selected installations require explicit addition. Moving a repository to another account ends coverage under its former installation.
- An app cannot use another app's key, installation ID or conversion code to claim that app's identity. Narrowing a credential beyond the approved grant fails.
- Queued retries and manual redeliveries of ordinary events respect current suspension and repository selection. Lifecycle notices identify the change even after removal.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Users may register apps in personal settings when enabled. Organization owners may register them in organization settings. Enforce the configured limit per owning account. Owners can edit or delete their apps, manage keys and inspect deliveries.
- **FR-002** — Registration captures name, unique instance slug, description, homepage, logo, webhook address, active state and secret, callbacks, visibility, requested permissions and event subscriptions. Show the app ID and client credentials. Create one seat-free bot account named `<slug>[bot]` with no interactive sign-in.
- **FR-003** — Owners may generate up to two simultaneous RSA keys, download each private key once in PEM form, identify active public keys by SHA-256 fingerprint and delete either key with immediate effect on app authentication.
- **FR-004** — The public directory and direct app links allow an owner to install on their personal account or an organization they own. Private apps are installable only on their owning account. Before confirmation, list readable permission and event descriptions and offer all or selected repositories. Return the installation ID to the registered callback.
- **FR-005** — Every installation grants read-only metadata. Contents, issues, pull requests, commit statuses and checks, releases and packages each support none, read or write. Organization members supports none or read. Repository admins see covering installations in repository settings and may request an app, notifying account owners without granting access.
- **FR-006** — Only an app's signed assertion may identify the app, list or inspect its installations or issue installation tokens. Require RS256, a fingerprint identifying an active key of the issuing app, its app ID as issuer, issue time and expiry at most ten minutes apart, allowing 60 seconds of clock skew.
- **FR-007** — Issue a bot credential for one active installation with its approved permissions and selected repositories at issue time. Allow narrowing by repository name and permission. Later additions require a fresh credential. An app dropping a permission loses it on the next issuance and every prior credential expires within one hour.
- **FR-008** — Apply the same repository and operation limits to REST, Git over HTTP, LFS and package access. Holders can list the repositories their token currently reaches and revoke the current token. An expired or revoked token grants no access.
- **FR-009** — Installation owners can change selection, suspend, unsuspend or uninstall. Excluding a repository cuts off existing access to it immediately. Suspension blocks subsequent requests, token issuance and ordinary deliveries. Uninstall invalidates installation credentials permanently. Site admins can suspend across all accounts. Deleting an app ends all its installations and grants.
- **FR-010** — Support explicit user consent through the existing OAuth2 authorization-code flow with the app's client credentials and registered callback. User access defaults to eight hours, refresh access lasts 30 days, and users can revoke authorization. Each delegated action requires current permission from both the user and an active installation covering the resource.
- **FR-011** — For delegated commits made through the API, issues, comments, releases and reviews, show the human author and “via <app>”. Installation-token actions identify the bot.
- **FR-012** — Subscribe once across installations to push, create, delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events. Route repository events only for covered repositories and account events only for the relevant account and approved visibility.
- **FR-013** — Use one app webhook with the repository webhook payload format plus installation ID and account. Sign deliveries with the app secret using HMAC-SHA256 in X-Gitea-Signature. Provide Recent deliveries, retry and redelivery. Always issue installation-created, deleted, suspended and repository-added/removed notices independently of subscriptions.
- **FR-014** — Owners may change permissions, subscriptions, webhook settings and visibility. Notify each installation owner in-app and by email of permission or event changes, listing differences and marking changed lines “Updated”. Require owner approval before granting newly requested access or delivering newly requested ordinary event types.
- **FR-015** — Repository admins may add a covering app's bot to protected-branch push, merge and bypass allowlists. Allowlisting grants no additional repository or token permission. Apps with commit statuses and checks write access can publish both statuses and check runs usable as required checks.
- **FR-016** — Accept a manifest form from a developer website in signed-in personal or organization registration. Preview name, homepage (url), description, logo_url, hook_attributes (url and active), redirect_url, callback_urls, public, default_permissions and default_events. Apply the same ownership and registration limits as manual setup. One confirmation creates the app and first key and redirects with a single-use code valid ten minutes. Exchange returns app ID, client credentials, webhook secret and private key.
- **FR-017** — Preview and settings changes fetch logos under the same instance outbound-access policy, checking each of up to five redirects. Support explicitly permitted internal artifact hosts, a ten-second total timeout and the configured size limit. Resize accepted images to 256 × 256 and serve from instance avatar storage. Report invalid fields beside their submitted values with secrets masked. For a permitted logo response show status, content type and up to the first 2 KB of safe diagnostic text. Blocked destinations yield a policy error without response content.
- **FR-018** — Publish the PRD's app identity, installation discovery, token issuance, conversion, accessible repository listing, current token revocation, personal and organization app management and organization installation management operations in the instance's Swagger documentation. Management operations enforce the same owner checks as settings.
- **FR-019** — Instance-only settings under `[apps]` default to ENABLED=true, ALLOW_USER_APPS=true, INSTALLATION_TOKEN_LIFETIME=1h (maximum 1h), USER_TOKEN_LIFETIME=8h, MAX_APPS_PER_OWNER=100 and LOGO_MAX_SIZE=1MB. Disabling Apps stops app operations and deliveries. Existing OAuth2 applications continue working.
- **FR-020** — Audit app creation, edits (changed fields), deletion, key creation/deletion, installation creation/deletion, suspension/resumption, repository selection and token issuance (installation, repository count and permissions). Keep secret values out of audit records. Report registered apps, active installations, hourly token issuance, delivery success rate and matched machine-user retirements.

### Key Entities

- **App and bot account** — The owner controls one registration and its identifiable automation author across all installations.
- **Installation** — One account's grant to one app, including reviewed permissions, events, repository selection and suspension state.
- **App key and installation token** — The key proves app identity. Each expiring installation credential authorizes a bounded set of actions as the bot.
- **User authorization** — A revocable relationship between a person and an app that enables attributed actions within their shared permissions.
- **Manifest and conversion code** — Proposed registration settings and a time-limited claim to the confirmed registration's initial credentials.
- **Delivery** — A signed event associated with an installation, its delivery outcome and redelivery history.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By June 2027, design partners deactivate at least 30% of their baseline machine users after installing a matching app. Count each retired account once, with the partner confirming the replacement.
- **SC-002** — In the partner walkthrough a developer registers a configured app with one confirmation and an owner installs it on twelve selected repositories without developer assistance. A thirteenth repository remains inaccessible.
- **SC-003** — Across all four supported access surfaces, zero requests started after suspension succeed for the affected installation. An unrelated active installation remains usable.
- **SC-004** — In the release walkthrough, reviewers correctly identify the author of both releases and the app responsible for each, using only the displayed attribution.
- **SC-005** — A developer rotates a key while maintaining an active installation, with zero additional seats and zero personal credentials required.

## Assumptions

- G4 and the incident-response flow take precedence over PRD FR-7's grace period. An operation already authorized can finish. Each subsequent operation requires fresh authorization. Unsuspension permits fresh installation tokens and does not revive previously suspended tokens.
- PRD FR-10's readability condition determines repository discovery. Delegated writes additionally require the human's permission for that action, preserving the meaning of human authorship. GitHub documents that same consent and delegation boundary. GitLab's project access tokens provide related prior art for scoped API and Git access. [GitHub delegated access](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-with-a-github-app-on-behalf-of-a-user) · [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)
- G2's owner review applies to expansions as well as initial installation. Existing grants continue at their approved level pending review. Changing visibility to private prevents new third-party installations and preserves existing grants until removed.
- Internal logo hosts require instance approval, including redirect destinations. Diagnostics expose only safe text from allowed sources. Lifecycle notices are the exception to the ordinary event cutoff, subject to the receiver being enabled and the instance permitting outbound delivery.
- Public install counts are visible only to site admins. Use a dedicated site administration Apps page. Ship basic check runs in 1.29 and defer annotations. Use “bot account” throughout the UI.
- Target a configurable design-partner beta from the installation/token milestone, partner review on 19 January 2027, freeze on 5 February and release on 12 March. Existing account roles, repository protection, OAuth2, notifications, webhooks and avatar storage are dependencies. Marketplace, billing, app reviews, federation, hosting app code, replacing OAuth2 applications and fine-grained personal tokens are outside this release.
