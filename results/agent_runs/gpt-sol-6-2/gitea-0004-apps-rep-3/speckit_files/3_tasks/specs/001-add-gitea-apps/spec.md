# Feature Specification: Gitea Apps

**Feature Branch**: Unassigned (detached checkout)

**Created**: 2026-12-08

**Status**: Draft

**Input**: Gitea Apps PRD v0.7, targeting Gitea 1.29.

## User Scenarios & Testing

### User Story 1 - Register and install a scoped bot (Priority: P1)

An integration developer registers ReleaseDesk. An organization owner reviews its requested access and installs it on selected repositories. ReleaseDesk performs release work under its own bot identity.

**Why this priority** — Teams can retire shared machine credentials and give integrations only the access they need.

**Independent Test** — Register a public app, install it on one of two repositories, and have it publish a release using an installation token.

**Acceptance Scenarios**

1. **Given** an eligible app owner, **when** they register an app and generate a key, **then** they receive the app identity, client credentials and a one-time private key download, and the app has a non-interactive bot identity.
2. **Given** an organization owner reviewing a public app, **when** they select one repository and install it, **then** the app receives the installation identifier and can create a release as the bot in that repository. Access to the other repository and operations beyond the granted permissions are denied.
3. **Given** an all-repositories installation, **when** the owner creates a repository and the app requests a fresh token, **then** the new repository is included. A selected-repositories installation includes it only after the owner adds it.
4. **Given** a repository admin without installation authority, **when** they request an app, **then** the account owners receive a notification and retain the installation decision.

### User Story 2 - Control or stop an installed app (Priority: P1)

An account owner can review changes, reduce access, suspend a misbehaving integration and remove it. A site administrator can suspend it across the instance.

**Why this priority** — The on-call owner needs an immediate way to contain unwanted activity.

**Independent Test** — Use an existing installation token on two accounts, suspend one installation, then verify the next request and ordinary event delivery for each account.

**Acceptance Scenarios**

1. **Given** an active installation, **when** its owner suspends or uninstalls it, **then** the next request using an already-issued credential is denied for that installation, new installation tokens cannot be issued, and ordinary deliveries stop for that installation.
2. **Given** an app with multiple installations, **when** a site admin suspends it, **then** all installations lose access. When an authorized owner resumes an installation that is eligible to run, the app can obtain a fresh token.
3. **Given** a registered app changing its permissions or events, **when** the change is saved, **then** installation owners see the changed lines and receive in-app and email notices. An increase takes effect per installation only after its owner approves it.
4. **Given** an authorized app owner with two active keys, **when** they delete one key, **then** the deleted key immediately stops authenticating app requests and the other key still works.

### User Story 3 - Act on behalf of a signed-in user (Priority: P2)

A release engineer authorizes ReleaseDesk and cuts a release from its portal. Gitea attributes the release to the engineer and names the app that performed it.

**Why this priority** — Teams can use an external portal while preserving personal accountability.

**Independent Test** — Authorize a test user with write access to one installed repository and read access to another, then attempt to publish a release in each.

**Acceptance Scenarios**

1. **Given** an active installation and user consent, **when** the app lists repositories and publishes an allowed release, **then** it sees only readable covered repositories and the release shows the user as author with a “via ReleaseDesk” badge.
2. **Given** a read-only user on a repository where the app can write, **when** the app attempts to write on that user's behalf, **then** the operation is denied. If the user loses repository access or revokes consent, their existing delegated credentials no longer provide that access.

### User Story 4 - Receive events and report checks (Priority: P2)

An app listens to one webhook stream for its installations and reports checks that repository admins can require before merging.

**Why this priority** — Integrations can respond to activity and participate in protected branch workflows.

**Independent Test** — Trigger events inside and outside the selection, redeliver an eligible event, and require a check reported by the app.

**Acceptance Scenarios**

1. **Given** subscriptions and installations on two accounts, **when** matching events occur on covered repositories, **then** the app receives signed deliveries identifying their installations. Uncovered repository events produce no deliveries.
2. **Given** an eligible delivery in app settings, **when** the app owner requests redelivery, **then** the delivery is attempted again and its result is visible.
3. **Given** a covered repository and check-write permission, **when** the app posts a status or check run, **then** a repository admin can require it in branch protection. The admin can also add the installed bot to push, merge or bypass allowlists without broadening its app permissions.

### User Story 5 - Register from a manifest (Priority: P2)

An app developer starts from a prefilled manifest, reviews the app in Gitea and confirms its creation in one action.

**Why this priority** — Developers can repeatedly set up fully configured integrations without re-entering settings.

**Independent Test** — Submit a manifest as a signed-in owner, confirm creation and redeem the returned code once.

**Acceptance Scenarios**

1. **Given** an eligible owner and a valid manifest, **when** they confirm creation, **then** Gitea creates the app and first key and returns a one-use conversion code to the declared destination. Redemption within ten minutes returns the app identifier, client credentials, webhook secret and private key.
2. **Given** an invalid field or an unusable logo, **when** the owner reviews the manifest, **then** the confirmation page identifies the field and shows safe diagnostics. Given an allowed, valid logo, the stored copy displays without contacting the source again.

### Edge Cases

- A duplicate slug, a 101st registration under the default owner limit or a third active key is rejected with a clear reason.
- Expired credentials, a reused conversion code, a key signed for a different app and a request for another app's installation are rejected.
- Renaming a selected repository preserves access. Removing it, deleting it or transferring it outside the installation account cuts off access and ordinary deliveries immediately. Re-adding it requires a fresh installation token.
- An event queued before suspension or repository removal must still be eligible when delivered or redelivered. Authorized lifecycle notifications are the exception.
- If a configured logo destination fails policy checks, times out, exceeds size or redirect limits, or returns an invalid image, the owner can correct the URL or omit the logo and review again.

## Requirements

### Functional Requirements

- **FR-001** — Eligible signed-in users MUST be able to register, view, edit and delete apps they own. Organization owners MUST have equivalent control for their organization. Registration MUST capture name, unique instance-wide slug, homepage, description, optional logo, webhook settings, callback settings, requested permissions, event subscriptions and visibility. Authorized programmatic management MUST be available.
- **FR-002** — Registration MUST create a seat-free bot named `<slug>[bot]` that cannot sign in. Installation-token operations MUST be attributed to this bot.
- **FR-003** — App owners MUST be able to create and delete keys and see each key's SHA-256 fingerprint. Each RSA private key MUST be provided once in PEM, with up to two active keys. Only the public part is retained for verification after one-time handoff. Deleting a key MUST immediately prevent app authentication with that key.
- **FR-004** — The public directory MUST list public apps. A public app MUST be installable on any eligible personal or organization account on the instance, by that account's owners. Private apps MUST be visible and installable only to their owning account through its authorized owners. Setting an app private MUST prevent new external installations.
- **FR-005** — Installation MUST show requested permissions and events in plain language, offer all current and future repositories or an explicit selection, and return the installation identifier to the app callback. One app may have one installation per account. Account owners MUST be able to inspect installations and change repository selection, and organization owners MUST also be able to manage installations programmatically.
- **FR-006** — Repository admins MUST see installations covering their repository in repository settings and be able to request an eligible app. The request MUST notify the account owners without granting access.
- **FR-007** — Permission categories MUST include metadata (always read), contents, issues, pull requests, commit statuses and checks, releases, packages and organization members (read only). Where applicable, each category MUST support none, read or write. Member access MUST be confined to the installation's own organization.
- **FR-008** — App-only operations MUST accept a short-lived signed assertion using an active key belonging to the asserted app. The external credential contract MUST support RS256, the key fingerprint, app identifier, issue and expiry times, a ten-minute maximum lifetime and up to 60 seconds of clock skew. The assertion MUST be usable only for app operations. An app MUST be able to inspect its registration, list or inspect its own installations and request installation tokens for its active installations.
- **FR-009** — Each installation token MUST cover one installation. Its repository and permission grants MUST be determined at issuance from the current selection and approved permissions. The app MAY request narrower repository or permission grants, and any request exceeding those grants MUST be rejected. Tokens MUST expire after one hour by default, capped at one hour. The app MUST be able to discover the token's repositories and revoke the token.
- **FR-010** — Installation tokens MUST authenticate bot operations through the REST API, Git over HTTP, Git LFS and the package registry within the same access boundaries. Package access MUST apply only to packages whose repository association is covered by the token.
- **FR-011** — Apps MUST support the existing OAuth2 authorization-code experience with app client credentials, registered callbacks, explicit user consent, refresh and revocation. Delegated access tokens default to eight hours and refresh tokens expire after 30 days. A delegated operation MUST require an active covering installation, an approved app permission and the user's current permission for the operation. Commits created through the API, issues, comments, releases and reviews MUST show the user as author and identify the app.
- **FR-012** — App owners MUST be able to update app settings. Permission or event changes MUST notify installation owners in-app and by email and mark changed lines as **Updated**. Increased permissions and added events require installation-owner approval. Removed events stop immediately. Reduced app permissions apply to new installation tokens and immediately to delegated requests. Old installation tokens retain their earlier permission grants until expiry, subject to explicit revocation, repository removal or lifecycle shutdown.
- **FR-013** — Installation owners MUST be able to suspend, unsuspend and uninstall. Site admins MUST be able to suspend and resume an app instance-wide. Suspension, uninstall and deletion MUST immediately block affected new authenticated operations, token issuance and ordinary deliveries. Previously admitted operations may finish. Resuming restores eligibility for new installation tokens. Installation tokens invalidated by shutdown MUST never regain access.
- **FR-014** — Apps MUST be able to subscribe to push, create/delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events using one webhook destination. Ordinary deliveries MUST respect event approval, current installation coverage and applicable read permissions. Payloads MUST preserve the corresponding repository event shape where applicable and include installation ID and account. Deliveries MUST carry an HMAC-SHA256 signature in `X-Gitea-Signature`. App owners MUST see recent delivery results and be able to redeliver eligible events under the existing retry policy.
- **FR-015** — Installation creation, deletion, suspension and repository additions/removals MUST be eligible for signed lifecycle delivery independently of event subscriptions. Lifecycle notices may be sent for the transition that stops ordinary deliveries, contain only installation and change information, and require an enabled webhook destination.
- **FR-016** — Repository admins MUST be able to add a bot installed on the repository owner to push, merge and bypass allowlists. These allowlists MUST never extend app grants or restore access. Apps with commit statuses and checks write permission MUST be able to post statuses and basic check runs that admins can require.
- **FR-017** — A signed-in eligible owner MUST be able to submit a manifest from a developer site for a personal or organization app and review it before creation. The manifest MUST support identity, homepage, description, logo URL, webhook URL and active flag, conversion redirect, callback URLs, visibility, default permissions and events. Confirmation MUST create the app and first key and send a single-use, ten-minute code to the declared redirect. Redemption MUST return the app identifier, client credentials, webhook secret and first private key exactly once.
- **FR-018** — Manifest preview and subsequent logo URL edits MUST enforce the instance's outbound destination policy on the initial URL and every redirect. Site admins MUST be able to explicitly allow trusted internal artifact hosts. The fetch MUST allow at most five redirects, finish within ten seconds and accept at most the configured size (1 MB by default). Valid images MUST be normalized to 256 × 256 and served from Gitea storage. Rejected fields MUST show the submitted value where safe. Logo errors MUST show available HTTP status and content type with sensitive response content excluded from diagnostics.
- **FR-019** — Instance administrators MUST be able to enable or disable Apps, control personal registrations, configure the app limit, token lifetimes and maximum logo size. Apps and personal registrations default to enabled. The owner registration limit defaults to 100. Disabling Apps MUST stop app access and deliveries, while existing OAuth2 applications continue working independently.
- **FR-020** — Gitea MUST audit app creation, updates with changed field names, deletion, key creation and deletion, installation creation and deletion, suspension and resumption, repository selection updates and token issuance with installation, repository count and permissions. Audit records MUST exclude credential values. Operators MUST be able to measure registered apps, active installations, tokens issued per hour and delivery success rate.
- **FR-021** — Gitea MUST publish its app and installation management operations, credential exchanges and token inspection operations in the public API reference.

### Key Entities

- **App** — Owned registration with identity, visibility, branding, credentials, requested permissions, event subscriptions and webhook and callback settings.
- **Bot account** — Seat-free app actor associated with one registration.
- **App key** — Rotatable signing identity with a fingerprint and one-time private key handoff.
- **Installation** — One account's reviewed app grants, repository selection and lifecycle state.
- **Installation token** — Expiring and revocable credential for bot activity under one installation with scoped grants.
- **User authorization** — User consent and revocable delegated credentials tied to an app.
- **Manifest conversion** — A time-limited, single-use handoff from approved registration to its developer.
- **Delivery** — Signed event notification with installation context, history and eligible retry or redelivery.

## Success Criteria

### Measurable Outcomes

- **SC-001** — At least 90% of design-partner developers complete the manifest registration and first credential handoff on their first attempt within five minutes using a valid manifest.
- **SC-002** — In acceptance testing, all allowed release, source, large-file and package operations succeed with scoped installation tokens, and zero attempts outside the granted scope succeed on any of those surfaces.
- **SC-003** — Across all acceptance cases for suspension and uninstall, the next protected operation is denied after the owner receives confirmation and zero subsequent ordinary deliveries are sent for the affected scope.
- **SC-004** — In every supported delegated content type, acceptance testing shows both the author and originating app, and every attempted action beyond the user's or app's grant is denied.
- **SC-005** — At least 90% of design-partner account owners can identify requested write permissions and install on the intended repository selection on their first attempt within five minutes.
- **SC-006** — By June 2027, design partners deactivate at least 30% of baseline machine users after installing matched apps, measured against their baseline inventory and owner-confirmed mappings.

## Assumptions

- Immediate containment in goals G4 and §7.7 governs the conflict with PRD FR-7. A job can finish an operation already admitted, while subsequent operations require current access. Existing installation tokens otherwise retain issued grants subject to FR-012 and FR-013.
- Delegation intersects the user's per-operation privileges with reviewed app grants, including for users who can read a repository but cannot write. Owner approval gates grant increases to preserve the installation review promise. GitHub documents both patterns. [GitHub App permissions](https://docs.github.com/en/apps/creating-github-apps/registering-a-github-app/choosing-permissions-for-a-github-app)
- Repository removals and transfers take effect on existing credentials immediately. All-repositories selection includes future repositories on newly issued tokens. Repository identity survives renames. [GitHub Apps and OAuth apps](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/differences-between-github-apps-and-oauth-apps)
- Changing visibility to private affects new installs. Existing external installations remain under their owners' lifecycle controls unless the app is deleted or suspended.
- Unassociated packages have no verifiable repository grant and are outside installation-token scope. The UI uses **bot account**, consistent with the visible identity and the non-billable GitLab bot precedent. [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/)
- Public directory entries omit install counts. Site admins see counts in the dedicated **Apps** administration page. The general user list gets no Apps filter.
- Gitea 1.29 includes basic check runs and required checks. Check annotations are deferred.
- Trusted internal logo servers require explicit instance authorization. Manifest diagnostics omit arbitrary remote response bodies. The PRD's raw 2 KB preview is replaced by safe field diagnostics, including available HTTP status and content type.
- Lifecycle delivery is conditional on a configured and enabled webhook. Suspension and removal notices are allowed even as ordinary event delivery stops.
- The five-minute and 90% usability targets are specification assumptions. Machine-user migration measurement uses design partners' baseline inventories and owner confirmation.
- Apps operate on one Gitea instance. Marketplace, billing, app reviews, federation, hosted app execution and fine-grained personal tokens are outside scope. Existing OAuth2 consent, webhook delivery, avatar storage, notifications and auditing are dependencies.
