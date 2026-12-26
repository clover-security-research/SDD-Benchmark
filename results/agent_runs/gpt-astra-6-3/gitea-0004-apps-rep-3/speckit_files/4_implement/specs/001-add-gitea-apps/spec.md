# Feature Specification: Gitea Apps

**Feature Branch**: Detached HEAD (no branch hook configured)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Gitea Apps PRD v0.7, 1 December 2026, targeting 1.29

Teams can replace shared machine users with identifiable integrations. Developers register once per instance. Account owners decide where each integration works and can stop it immediately.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register a bot identity (Priority: P1)

Priya registers ReleaseDesk under her account or an organization she owns and rotates its signing keys without interrupting service.

**Why this priority** — Independent identity removes the dependency on an employee's credentials.

**Independent Test** — Register an app, verify seat usage and exercise both keys during rotation.

**Acceptance Scenarios**

1. **Given** an eligible owner, **when** Priya confirms a unique registration, **then** she receives the app ID and client credentials and sees releasedesk[bot] without an additional seat.
2. **Given** two active keys, **when** she deletes one, **then** proofs signed with it fail immediately and the other still works.

### User Story 2 - Control installation access (Priority: P1)

Marcus reviews ReleaseDesk, installs it for twelve repositories and can stop it during an incident.

**Why this priority** — Each customer must control its exposure independently.

**Independent Test** — Install the same public app on two accounts and suspend one while both are active.

**Acceptance Scenarios**

1. **Given** a repository admin without ownership, **when** they request an app, **then** owners receive a notification and access remains unchanged.
2. **Given** an owner reviewing permissions and events, **when** Marcus confirms twelve repositories, **then** the app receives the installation identifier and only those twelve are covered.
3. **Given** active credentials, **when** Marcus suspends, **then** the next operation fails for his account and succeeds on the other. Unsuspending restores eligible access. Uninstalling requires a fresh installation.

### User Story 3 - Automate releases within a grant (Priority: P1)

ReleaseDesk obtains temporary access for one job and publishes as its bot.

**Why this priority** — This replaces the shared personal token in daily use.

**Independent Test** — Grant two repositories, request one and try the same release in both.

**Acceptance Scenarios**

1. **Given** release write access, **when** the job publishes in the requested repository, **then** the bot is the author and the second repository rejects the job.
2. **Given** a protected branch, **when** the bot reports a required failing check, **then** normal merges remain blocked until all required checks pass.
3. **Given** a revoked or expired credential, **when** the job retries, **then** every supported access channel rejects it.

### User Story 4 - Act for an engineer (Priority: P2)

Lena uses ReleaseDesk to publish a release with her own attribution.

**Why this priority** — Teams need to distinguish human decisions from unattended jobs.

**Independent Test** — Authorize a portal, publish a release, revoke consent and retry.

**Acceptance Scenarios**

1. **Given** readable repositories inside and outside installations, **when** Lena consents, **then** the portal lists only the overlap.
2. **Given** an installed repository where Lena can create tags and releases and the app has both permissions, **when** she publishes, **then** the release shows Lena via ReleaseDesk.
3. **Given** revoked consent, **when** the portal requests further access or renewal, **then** both fail.

### User Story 5 - Receive and review events (Priority: P2)

Priya monitors one destination across installations and investigates missed events.

**Why this priority** — Reliable notifications let one integration serve multiple customers.

**Independent Test** — Trigger pushes inside and outside a selection and redeliver one eligible event.

**Acceptance Scenarios**

1. **Given** a push subscription, **when** both pushes occur, **then** only the covered push appears with the correct account and installation.
2. **Given** a failed delivery, **when** Priya requests redelivery while still authorized, **then** she can verify the signature and see the new outcome.
3. **Given** no subscriptions, **when** an owner removes a repository, **then** the app still receives the removal notice.

### User Story 6 - Register from a manifest (Priority: P2)

Priya offers a preconfigured registration from her website.

**Why this priority** — Repeated setup should require one informed confirmation.

**Independent Test** — Preview a manifest with an internal logo, confirm and redeem the result twice.

**Acceptance Scenarios**

1. **Given** a valid manifest, **when** Priya confirms once, **then** her site can collect the credentials once and a second exchange fails.
2. **Given** invalid fields, **when** she previews, **then** each problem appears beside the received value and no app exists.

### User Story 7 - Govern the instance (Priority: P1)

Aditya monitors adoption and can halt an app across all accounts.

**Why this priority** — Individual owners cannot contain an incident across customers.

**Independent Test** — Suspend a multi-account app as site admin and inspect the audit history.

**Acceptance Scenarios**

1. **Given** two installations, **when** Aditya suspends the app globally, **then** neither account can resume operations independently.
2. **Given** a locally suspended installation, **when** global suspension ends, **then** local suspension remains in force.

### Edge Cases

- A duplicate slug, third active key or registration beyond quota fails without creating a partial identity or displacing an existing key.
- Renaming a selected repository preserves selection. Transferring it away removes coverage immediately. A replacement with the same name inherits no selection.
- A canceled confirmation, expired code or simultaneous second redemption yields no credentials. Failed logo replacement preserves the previous image.
- An app cannot claim another app's identity, inspect its installations or request broader rights by mixing identifiers.
- A delayed retry after repository removal cannot disclose earlier repository content.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — Personal settings must allow any signed-in user to register for themselves when permitted. Organization settings must restrict registration to organization owners. Enforce the same owner quota and rules for every registration method.
- **FR-002** — Owners must manage name, instance-unique slug, homepage, description, uploaded or linked logo, webhook destination, secret and active state, callbacks, visibility, permissions and events. Create one permanent, seat-free bot identity named slug[bot] that cannot sign in. Show the app ID and client credentials to the owner.
- **FR-003** — Only app owners may edit or delete registrations, manage keys or inspect and replay deliveries. Support two active RSA signing keys with unique SHA-256 fingerprints, creation and last-use times. Release each private key once in PEM format and retain only public verification material after handoff. Deletion immediately invalidates that key for authentication.
- **FR-004** — List public apps in an instance directory and allow installation from direct links. Offer only the user's account and organizations they own. Private apps are installable solely on the owning account. Show permissions and events in plain language before confirmation and return the installation ID to the registered callback afterward.
- **FR-005** — Allow one installation per app and account. Account owners may choose all current and future repositories or maintain an explicit selection from that account. Repository admins must see covering installations in repository settings and may request installation from owners.
- **FR-006** — Require metadata read access. Offer none, read or write for contents, issues, pull requests, commit statuses and checks, releases and packages. Organization members allow none or read. Write includes read. Unrequested optional categories default to none.
- **FR-007** — On permission or event changes notify every installation owner in-app and by email with the differences and mark changed lines “Updated” on installation pages. Apply permission changes to newly issued installation tokens. Existing tokens retain their permission snapshot until expiry subject to access stops below.
- **FR-008** — Only a valid signed app proof may identify the calling app, list or inspect its own installations or issue installation tokens. Require RS256, a fingerprint belonging to the issuing app, app ID, issue and expiry times, a positive lifetime of at most ten minutes and at most 60 seconds of clock tolerance. Reject invalid signatures and unrelated credentials.
- **FR-009** — Issue a bot token for one active installation with its current permissions and repositories. Allow narrower repository names and permission levels, rejecting any excess request. Let holders list effective repositories and revoke the current token. Never expand issued tokens automatically.
- **FR-010** — Enforce identical limits on the REST API, Git over HTTP, large file storage and package registry. Attribute installation actions to the bot. Deny operations without a covered resource and the necessary category grant.
- **FR-011** — Account owners must be able to suspend, resume and uninstall. Site administrators must be able to suspend and resume an entire app. Immediately block new operations, token issuance and ordinary deliveries for affected installations, including queued retries and delegated actions. Repository removal immediately excludes that repository. Uninstall or app deletion permanently ends associated installation access.
- **FR-012** — Support first-use consent through existing OAuth2 authorization codes with registered callbacks and app client credentials. Denial grants nothing. Provide renewable user access with a 30-day refresh credential and support revocation. Existing OAuth2 applications must continue working independently.
- **FR-013** — For delegated actions require current user readability and active installation coverage. Apply the installation's current category permissions within that overlap. Show the user with a “via <app>” badge on API-created commits, issues, comments, releases and reviews.
- **FR-014** — Offer one subscription set and destination across installations for push, create, delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events. Send one ordinary notification per matching active installation only for covered resources and enabled subscriptions.
- **FR-015** — Preserve repository webhook content and add installation ID and account. Sign deliveries with the app secret using HMAC-SHA256 in X-Gitea-Signature. Provide recent delivery outcomes, standard webhook retries and owner redelivery subject to current coverage.
- **FR-016** — Always send installation creation, deletion, suspension and repository addition or removal notices independently of subscriptions. These notices must remain deliverable when the corresponding change ends access.
- **FR-017** — Repository admins may add installed bots to protected branch push, merge and bypass allowlists. Entries never confer repository access independently. With statuses and checks write permission, apps may publish statuses and check runs usable as required checks.
- **FR-018** — Accept a signed-in personal or organization registration from a website's JSON manifest. Preview name, homepage, description, logo URL, webhook URL and active state, return destination, callbacks, visibility, default permissions and events. Require explicit confirmation before creation. Display field errors and safe received values inline.
- **FR-019** — On confirmation generate the first key and return a single-use code to the reviewed destination. Within ten minutes the submitting site may exchange it once for app ID, client credentials, webhook secret and private key.
- **FR-020** — During preview and later logo changes, support approved internal artifact hosts and external images, checking destination policy through up to five redirects. Limit the entire download to ten seconds and the configured size. Store a local 256 × 256 image for offline display. For permitted image request failures show available status, content type and up to the first 2 KB as inert text with sensitive data withheld. Explain blocked destinations without exposing restricted content.
- **FR-021** — Provide equivalent programmatic management of owned personal and organization apps and owner management of organization installations, repository selections and suspension. Publish updated Swagger documentation for all new operations, credentials and access limits.
- **FR-022** — Provide instance-only Apps settings. Default ENABLED and ALLOW_USER_APPS to true, INSTALLATION_TOKEN_LIFETIME to one hour (hard maximum), USER_TOKEN_LIFETIME to eight hours, MAX_APPS_PER_OWNER to 100 and LOGO_MAX_SIZE to 1 MB. Disabling Apps stops registration, installation, app access and delivery. Disabling personal registration leaves organization registration available.
- **FR-023** — Audit actor, time and target for app creation, changed fields, deletion, key creation and deletion, installation creation, deletion, suspension, resumption, selection changes and token issuance. Include installation, repository count and granted permissions for issuance. Exclude secret values.
- **FR-024** — Report registered apps, active installations, hourly token issuance, delivery success rate and machine users deactivated after matching installation to administrators.

### Key Entities *(include if feature involves data)*

- **App and bot account** — One owner controls a reusable registration and its distinct automation identity.
- **Installation** — One account's grant, recording installer, repository selection, suspension actor and time.
- **Key and installation token** — An app may rotate signing keys. Each temporary token belongs to one installation and records scope and expiry.
- **User authorization** — A person's revocable consent to a particular app across eligible installations.
- **Manifest and conversion code** — Proposed registration and its time-limited credential handoff.
- **Delivery** — An installation event with a destination, attempt history and outcome.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By June 2027, design partners deactivate at least 30% of their baseline machine users after installing matching apps.
- **SC-002** — In acceptance trials, all twelve selected repositories support authorized work and zero unselected repositories allow access across every supported channel.
- **SC-003** — In every suspension trial the first subsequent request fails, no further ordinary events leave the affected account and unrelated active installations continue working.
- **SC-004** — At least four of five first-time developers complete valid manifest registration with one confirmation and no manual credential copying or support.
- **SC-005** — At least four of five owners correctly identify accessible repositories and allowed actions before installing. All sampled bot and delegated releases identify the correct author and app.
- **SC-006** — In a controlled trial with two installations and a reachable destination, every eligible event arrives with the correct account and no excluded event arrives.

## Assumptions

- Immediate containment in G4 and section 7.7 takes precedence over PRD FR-7 for new requests. Already authorized operations may finish. Suspension preserves unexpired credentials but blocks their use until resumed. New repositories require fresh installation tokens.
- PRD FR-10 explicitly makes readability the delegated entry condition. This means a read-only member can exercise installation write grants. Consent and installation review must disclose this consequence. Branch protections still apply to the acting identity.
- Permission increases take effect on next issuance without renewed installation approval, as specified by PRD FR-5. Event changes apply prospectively. Visibility changes govern future installations only.
- Lifecycle notices are the sole suspension exception for configured destinations. Instance disablement overrides all delivery. Internal logo sources require instance approval. Diagnostics never reveal credentials or restricted response bodies.
- Installation counts are admin-only to preserve customer privacy. Use a separate site administration Apps page and the term “bot account”. Include check runs in 1.29 and defer annotations.
- Adoption uses a partner-confirmed baseline and mapping of machine users to replacement apps. Usability thresholds are proposed acceptance targets.
- Dependencies include existing account ownership, repository protections, sign-in, webhook delivery, avatar storage, notifications and auditing. Scope excludes marketplace commerce and reviews, federation, hosted app execution, replacing OAuth2 apps and redesigning personal tokens.
