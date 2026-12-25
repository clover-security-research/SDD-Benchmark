# Feature Specification: Gitea Apps

**Feature Branch**: None (detached checkout)
**Created**: 2026-12-24
**Status**: Draft
**Input**: Gitea Apps PRD v0.7, 1 December 2026, targeting Gitea 1.29

Teams can retire shared machine accounts by installing an integration that has its own identity. Account owners control where it works and can stop it immediately. People using an external tool can take actions under their own names.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an identifiable integration (Priority: P1)

Priya registers ReleaseDesk in personal or organization Apps settings and rotates its signing keys without interrupting service.

**Why this priority**: Every installation needs a verifiable identity independent of an employee.

**Independent Test**: Register an app, check seat usage and try both keys before and after rotation.

**Acceptance Scenarios**:

1. **Given** an eligible owner below quota, **when** Priya saves a valid registration, **then** she receives the app ID and client credentials and sees releasedesk[bot] with no additional billed seat.
2. **Given** two active keys, **when** she requests a third, **then** creation fails until she deletes one and only the remaining key continues to authenticate.

### User Story 2 - Choose and stop access (Priority: P1)

Marcus reviews ReleaseDesk, installs it on twelve repositories and later stops it during an incident.

**Why this priority**: Owners need control before and after granting access.

**Independent Test**: Use two accounts with active installations and compare access before suspension, during suspension and after removal.

**Acceptance Scenarios**:

1. **Given** a repository admin who lacks ownership, **when** they request the app, **then** owners receive a notification and no access changes.
2. **Given** a public directory entry, **when** Marcus reviews permissions and events and confirms twelve repositories, **then** only those twelve appear in scope and the app receives the installation ID.
3. **Given** running integrations, **when** Marcus suspends one, **then** its next request fails and ordinary deliveries stop while the other account continues. Unsuspending restores service. Uninstalling requires a fresh installation.
4. **Given** multiple installations, **when** Aditya suspends the app site-wide, **then** all stop and account owners cannot override the decision.

### User Story 3 - Automate releases as a bot (Priority: P1)

ReleaseDesk obtains time-limited access for one job and reports the result under its bot identity.

**Why this priority**: This replaces the shared personal credential.

**Independent Test**: Issue a token for one of two selected repositories and attempt the same release in each.

**Acceptance Scenarios**:

1. **Given** release write access narrowed to billing-api, **when** the job publishes, **then** billing-api shows the bot as author and the other repository rejects publication.
2. **Given** a protected branch requiring a check, **when** the authorized bot reports success, **then** the check is satisfied and all other branch rules still apply.
3. **Given** an expired or revoked token, **when** the bot retries any operation, **then** it must obtain a new token.

### User Story 4 - Act as the signed-in engineer (Priority: P2)

Lena authorizes ReleaseDesk to cut releases in her name.

**Why this priority**: Engineers need personal attribution for work initiated outside Gitea.

**Independent Test**: Compare a writable repository, a readable one and an uninstalled one using Lena's authorization.

**Acceptance Scenarios**:

1. **Given** first use, **when** Lena declines consent, **then** ReleaseDesk receives no user access.
2. **Given** consent and matching rights, **when** Lena creates a tag and release, **then** the release credits Lena via ReleaseDesk. The read-only repository rejects publication and the uninstalled one is absent.
3. **Given** a revoked grant, **when** ReleaseDesk attempts use or renewal, **then** both fail.

### User Story 5 - Receive events and review changes (Priority: P2)

Priya monitors one event stream while installation owners track changes to access.

**Why this priority**: Integrations need reliable triggers and owners need visibility into changes.

**Independent Test**: Trigger pushes inside and outside a selection, retry a failed delivery and change an event subscription.

**Acceptance Scenarios**:

1. **Given** an active push subscription, **when** both repositories receive pushes, **then** only the selected push appears in delivery history with its installation and verifiable signature.
2. **Given** a failed delivery still in scope, **when** Priya requests redelivery, **then** she sees the new outcome.
3. **Given** a changed subscription, **when** Priya saves, **then** each installation owner receives the difference by email and in Gitea and sees changed lines marked Updated.

### User Story 6 - Register from a manifest (Priority: P2)

Priya offers a Create on Gitea button with settings already filled in.

**Why this priority**: Teams can deploy repeated configurations without manual transcription.

**Independent Test**: Submit a manifest with an approved internal logo source, confirm once and redeem the result twice.

**Acceptance Scenarios**:

1. **Given** a valid preview, **when** Priya confirms, **then** the return destination receives a temporary code and only the first timely exchange yields credentials.
2. **Given** invalid fields or an unusable logo, **when** the preview opens, **then** errors appear beside affected values and no app exists.

### Edge Cases

- A duplicate slug, conflicting bot identity or simultaneous final quota requests must never create a partial registration or exceed quota.
- A transferred repository leaves the former account's scope immediately. An empty selection grants no repository access.
- A suspended account remains suspended after a site-wide hold ends. Reinstalling never restores credentials from a deleted installation.
- A sixth logo redirect, oversized response, timeout or invalid image produces a field error. A failed replacement preserves the previous logo.
- A queued event that loses eligibility before delivery must be withheld, including on retry or manual redelivery.

## Requirements *(mandatory)*

### Functional Requirements

#### Registration and discovery

- **FR-01** Gitea must let users manage their own apps and organization owners manage their organization's apps. Only those owners may edit or delete registrations, manage keys or inspect and replay deliveries. Deletion ends all associated access and preserves historical attribution.
- **FR-02** Registration must capture name, unique instance slug, homepage, description, uploaded logo, webhook destination, active state and secret, callback addresses, visibility, requested permissions and events. Create one seat-free bot named `<slug>[bot]` (with the actual slug) that cannot sign in. Show the owner the app ID and client credentials.
- **FR-03** Owners must be able to generate up to two active RSA keys, download each private key once in PEM form and identify each public key by its unique SHA-256 fingerprint and last use. Retain only public verification material after handoff. Deleting a key immediately invalidates proofs signed with it.
- **FR-04** List public apps in the instance directory and support direct links. Any user may install a public app personally or on an organization they own without developer involvement. Private apps are installable only on the owning account. Enforce eligibility even through direct links.
- **FR-05** Repository settings must show admins covering installations and let them request eligible apps from account owners. Only account owners may install, change selection, suspend, resume or uninstall.

#### Installation and automation

- **FR-06** Before confirmation show the target account, each permission level and event in plain language and a choice of all repositories including future additions or an explicit selection belonging to that account. Maintain one installation per app and account. Return its ID to the registered installation callback after success.
- **FR-07** Metadata is always readable within scope. Contents, issues, pull requests, commit statuses and checks, releases and packages each support none, read or write including read. Organization members support none or read only within the installed organization.
- **FR-08** Only a valid app-signed identity proof may retrieve the app's own details, list or inspect its installations or issue tokens for its active installations. Require RS256, a fingerprint identifying an active key belonging to the issuing app, app ID, issue and expiry times, a positive lifetime of at most ten minutes and at most 60 seconds of clock tolerance. Reject other credentials and cross-app requests. App proofs alone grant no repository access.
- **FR-09** Issue a bot token for one installation using current permissions and repositories. Allow optional narrowing by repository names and permission levels. Reject any expansion. Let the holder list effective repositories and revoke the current token. New grants and app permission edits apply on next issuance. Repository removals take effect immediately.
- **FR-10** Enforce the same token limits for REST, Git over HTTP, large file storage and packages. Deny operations without a covered resource and sufficient permission. Attribute installation activity to the bot. Expired tokens require fresh issuance.
- **FR-11** On suspension deny new access, including outstanding bot and delegated credentials, issuance and ordinary event delivery for that account immediately. Resume restores eligible access within original expiry. Uninstall permanently invalidates that installation's tokens. Site administrators must be able to suspend and resume across the instance from Site administration → Apps.
- **FR-12** Repository admins may add covering installations' bots to protected branch push, merge and bypass allowlists. Entries confer no access outside token limits. Status and checks write permission permits posting statuses and check runs usable as required checks.
- **FR-13** Provide documented programmatic equivalents for app identification, installation inspection, token issuance, scope listing, revocation, manifest exchange, personal and organization registration management and organization installation, selection and suspension management. Publish these operations in Gitea's interactive reference with the same authority restrictions.

#### Personal authorization

- **FR-14** Use Gitea's existing OAuth2 authorization-code sign-in with the app's client credentials and a registered callback. Require informed first-use consent. Support renewal with a 30-day refresh credential and user revocation. Reject unregistered destinations.
- **FR-15** List only repositories readable by the user within active installations. Each action must satisfy both current user rights and installation permissions. Show the user and a “via ReleaseDesk” style badge naming the app on commits created through Gitea's API, issues, comments, releases and reviews.

#### Events and changes

- **FR-16** Owners may edit visibility, webhook settings, permissions and subscriptions. For every permission or event change notify all affected installation owners in-app and by email with old and new values and mark changed lines Updated, including removals.
- **FR-17** Support one app-wide subscription for push, create, delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events. Send one ordinary delivery per eligible active installation to the enabled destination, restricted to selected repositories and permitted data. Account events require corresponding account access.
- **FR-18** Always send installation creation, deletion, suspension and repository addition or removal notices independently of subscriptions, including the final suspension or deletion notice. Keep these notices limited to lifecycle information.
- **FR-19** Preserve repository webhook format with added installation ID and account. Sign deliveries with the app secret using HMAC-SHA256 in X-Gitea-Signature. Apply existing webhook destination, retry and delivery policies. Show outcomes and redelivery in Recent deliveries.

#### Manifest setup

- **FR-20** Accept a signed-in personal or organization registration submission from a developer site with name, homepage, description, logo address, webhook address and active flag, return address, callbacks, visibility, default permissions and events. Preview the exact proposed app and require one explicit confirmation under normal ownership and quota rules.
- **FR-21** Generate the first key on confirmation. Return only a code to the confirmed return address. For ten minutes allow one exchange using the code alone for app ID, client credentials, webhook secret and private key. Refuse expired, concurrent duplicate and repeated exchanges.
- **FR-22** During preview and later logo changes fetch the image within ten seconds, following up to five redirects. Apply instance destination restrictions at every hop, supporting approved internal artifact servers. Store a local 256×256 copy for display without further third-party requests.
- **FR-23** Show invalid received values safely beside their fields, withholding secrets. For permitted logo responses show status, content type and up to the first 2 KB of safe diagnostic text. Withhold sensitive or unsafe content and explain omissions. Block confirmation until errors are corrected.

#### Administration and measurement

- **FR-24** Instance settings must default Apps and personal registration to enabled, owner quota to 100, logo limit to 1 MB, installation lifetime to one hour (hard maximum) and user lifetime to eight hours. Enforce configured limits on all entry paths. Disabling personal registration preserves organization registration. Disabling Apps stops app operations and delivery without disrupting existing OAuth2 applications.
- **FR-25** Audit actor, time and target for registration creation, edits with changed fields, deletion, key creation and removal, installation creation, deletion, suspension, resumption, selection changes and token issuance. Include installation, repository count and permissions for issuance. Exclude secrets and token values.
- **FR-26** Report registration totals, active installations, hourly token issuance, delivery success rate and machine accounts deactivated after installation of a matching app. Restrict installation counts to site administrators.

### Key Entities

- **App and bot account** — One owner controls the registration and its distinct automation identity across installations.
- **App key** — One of two possible active signing identities for a registration.
- **Installation** — One account's grant to one app, including selection, installer and suspension state.
- **Installation token** — A time-limited, optionally narrower grant for the bot.
- **User authorization** — Revocable consent linking a person to an app across eligible installations.
- **Manifest and conversion code** — Proposed settings and a one-time claim to the confirmed registration's credentials.
- **Delivery** — An event for a particular installation with attempt history and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-01** By 30 June 2027, design partners deactivate at least 30% of their baseline machine accounts after installing matching apps.
- **SC-02** At least nine of ten trial owners can select exactly twelve designated repositories and correctly explain the app's write access without assistance.
- **SC-03** In every suspension trial, the first subsequent access attempt fails across all supported channels and no ordinary event leaves for the suspended account. Unaffected accounts continue working.
- **SC-04** In attribution trials, every automated release identifies the bot, every delegated release identifies both engineer and app, and neither workflow consumes an extra seat.
- **SC-05** At least nine of ten developers with valid manifests complete registration without retyping settings or seeking help, with one confirmation each.
- **SC-06** In a two-account trial, every eligible event reaches the correct account stream once on successful first delivery, with zero out-of-selection disclosures.

## Assumptions

- The immediate-stop goal and suspension flow take precedence over PRD FR-7. Already authorized operations may finish. A running job cannot make further authorized requests while suspended. Normal app permission reductions can take up to one hour for outstanding bot tokens.
- Delegated writes require the engineer's own write rights. This deliberately narrows PRD FR-10's readable-repository rule to preserve personal authority and attribution. App permission edits otherwise follow the PRD's notification model without a second approval.
- Visibility changes govern future installs. Existing installations survive a switch to private until removed. The first registered callback handles installation returns.
- Mandatory lifecycle notices bypass ordinary delivery pauses when a destination exists and instance policy permits delivery. Global disablement overrides all delivery.
- Internal logo hosts require instance approval. Diagnostic previews prioritize confidentiality over the PRD's unrestricted response excerpt.
- For 1.29 use “bot account”, a separate admin Apps page without a user-list filter, admin-only installation counts and required check runs. Rich annotations are deferred.
- Existing account ownership, repository access, branch rules, sign-in, notifications, webhook delivery and avatar storage are dependencies. Partners identify matching machine accounts and record the baseline at beta entry. Trial thresholds are proposed acceptance targets.
- Scope ends at one instance. Marketplace, billing changes, app review, federation, code hosting, replacement of existing OAuth2 apps and finer personal tokens are excluded.
