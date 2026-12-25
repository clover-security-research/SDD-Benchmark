# Feature Specification: Gitea Apps

**Feature Branch**: Detached checkout, feature directory `001-add-gitea-apps`  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Gitea Apps PRD v0.7, 1 December 2026, targeting 1.29

Teams can replace shared machine users with identifiable integrations. Developers register once per instance. Each customer controls which repositories the integration reaches and can stop it independently.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an identifiable integration (Priority: P1)

Priya registers ReleaseDesk from personal or organization Apps settings and downloads its first key.

**Why this priority**: Automation needs a durable identity independent of employee credentials.

**Independent Test**: Register under each owner type and rotate keys without installing anywhere.

**Acceptance Scenarios**:

1. **Given** an eligible owner, **When** Priya saves a valid registration, **Then** she receives an app ID and client credentials and sees releasedesk[bot] without consuming a seat.
2. **Given** two active keys, **When** she deletes the older one, **Then** only the newer key can authenticate and she can generate another.

### User Story 2 - Approve and run scoped automation (Priority: P1)

Marcus reviews ReleaseDesk, selects two repositories and enables automated releases.

**Why this priority**: Repository choice makes vendor access acceptable to owners.

**Independent Test**: Install a registered app on two of three repositories and run a job narrowed to one.

**Acceptance Scenarios**:

1. **Given** a repository admin's request, **When** Marcus opens the notification, **Then** he can review permissions and events before granting any access.
2. **Given** release write access, **When** the narrowed job publishes, **Then** only the named repository accepts the release and credits releasedesk[bot].
3. **Given** an all-repositories installation, **When** Marcus creates a repository, **Then** the next unrestricted token includes it without further approval.

### User Story 3 - Stop or change access (Priority: P1)

Marcus stops a misbehaving installation while other customers continue working.

**Why this priority**: Owners need an immediate response to incidents.

**Independent Test**: Use live credentials in two accounts before and after a local suspension and a site-wide suspension.

**Acceptance Scenarios**:

1. **Given** a running job, **When** Marcus suspends, **Then** its next request fails and ordinary deliveries stop for his account only.
2. **Given** a locally suspended installation, **When** Aditya suspends and restores the app globally, **Then** that installation remains suspended.
3. **Given** an uninstalled app, **When** Marcus reinstalls, **Then** old installation credentials remain unusable.

### User Story 4 - Receive events and report checks (Priority: P2)

Priya manages a single event stream and reports results that repository admins can require before merge.

**Why this priority**: Teams can automate reviews without maintaining individual hooks.

**Independent Test**: Generate pushes inside and outside a selection and require a check on a protected branch.

**Acceptance Scenarios**:

1. **Given** a push subscription, **When** both repositories receive pushes, **Then** only the covered push appears, signed and labeled with its installation.
2. **Given** a failed delivery, **When** Priya redelivers it, **Then** she sees the new outcome in delivery history.
3. **Given** a required check, **When** it fails then passes, **Then** the check blocks merge until it passes.

### User Story 5 - Publish as the engineer (Priority: P2)

Lena authorizes ReleaseDesk to cut releases under her name.

**Why this priority**: Teams need to know who initiated a release.

**Independent Test**: Authorize once with one writable and one read-only installed repository and one uninstalled repository.

**Acceptance Scenarios**:

1. **Given** consent, **When** Lena lists repositories, **Then** she sees only the first two and can publish only in the writable one if the app also has permission.
2. **Given** a successful release, **When** a colleague views it, **Then** Lena appears as author with “via ReleaseDesk”.
3. **Given** revoked consent, **When** the portal attempts another action or renewal, **Then** both fail.

### User Story 6 - Register from a manifest (Priority: P2)

Priya starts on her website, reviews a prefilled registration and confirms once.

**Why this priority**: Repeated internal registrations need consistent settings with minimal re-entry.

**Independent Test**: Submit a complete manifest, confirm, retrieve credentials and repeat the exchange.

**Acceptance Scenarios**:

1. **Given** a valid manifest, **When** Priya confirms, **Then** her site receives a code redeemable once for the configured app's credentials.
2. **Given** an invalid field, **When** the preview opens, **Then** it identifies the field and problem without creating an app.

### Edge Cases

- Duplicate slugs, conflicting bot names, a third key or an exceeded registration limit leave no partial identity or credentials.
- A repository transferred away immediately leaves the old account's coverage. Removing the last selected repository grants access to none.
- A request naming even one unauthorized repository or permission fails as a whole. An empty explicit selection never means all.
- Declined consent, cancelled registration and expired or replayed conversion codes yield no credentials.
- A blocked logo destination, sixth redirect, oversized response, timeout or invalid image produces a field error. A failed replacement preserves the previous logo.

## Requirements *(mandatory)*

### Functional Requirements

#### Ownership and setup

- **FR-001** Any signed-in user may register personally when allowed. Only organization owners may register for their organization. Enforce the per-owner limit across both registration methods. Only the owning user or owning organization's owners may edit, delete, manage keys or inspect and replay deliveries.
- **FR-002** Support name, instance-unique slug, homepage, description, uploaded or linked logo, visibility, callback addresses, webhook address, secret and active state, permissions and events. Create one non-interactive, seat-free bot account named `<slug>[bot]` per app. Attribute installation actions to it.
- **FR-003** Fix metadata at read. Offer none, read or write for contents, issues, pull requests, commit statuses and checks, releases and packages. Organization members allow none or read only. Write includes read.
- **FR-004** Accept a signed-in website submission for either owner type with name, homepage, description, logo address, hook address and activation, return address, callback list, public flag, default permissions and events. Preview all settings and destination before explicit confirmation. Show invalid values safely beside field errors, concealing secrets.
- **FR-005** On confirmation create the app and first key and return a code to the confirmed destination. Within ten minutes exactly one exchange may return app ID, client credentials, generated webhook secret and private key.
- **FR-006** During preview and later logo changes, retrieve permitted images within ten seconds and the configured size limit, following at most five redirects. Apply instance destination policy at every hop, including explicitly permitted internal artifact hosts. Store a 256×256 local copy for offline display. For failed permitted downloads show available status, content type and a safe excerpt of the first 2 KB, withholding sensitive or non-displayable data.

#### Installation and control

- **FR-007** List public apps in the instance directory and support direct links. Offer installation only to the personal account holder or owners of the target organization. Private apps are installable only on their owning account. Show plain-language permissions and events and require confirmation of all current and future repositories or an explicit selection from that account. Return the installation ID to the registered callback.
- **FR-008** Repository admins can see covering installations in repository Apps settings and request an app. Notify account owners without granting access. Only account owners can change selection, suspend, restore or uninstall. Allow one installation per app and account.
- **FR-009** Site administrators can suspend and restore an app across all accounts from a dedicated Apps page. Either suspension blocks new installation credentials, ongoing access including delegated actions, and ordinary deliveries including retries and replays. Uninstall permanently removes that installation. App deletion ends all installations and grants.
- **FR-010** App owners can change permissions, subscriptions, hook settings and visibility. For permission or event edits notify every installation's owners in-app and by email with before and after values. Mark changed lines “Updated” on the installation page.

#### Credentials and attribution

- **FR-011** Allow two active RSA keys per app. Provide each private key once in PEM format and retain only its public counterpart and unique SHA-256 fingerprint. Display fingerprints and reject deleted keys immediately.
- **FR-012** Only signed app proofs may identify the authenticated app, list or inspect its installations and request installation tokens. Require RS256, an active key fingerprint belonging to the issuing app, a valid signature and issue and expiry times no more than ten minutes apart with 60 seconds of clock tolerance. Deny access to other apps' installations. App proofs alone grant no repository access.
- **FR-013** Issue a bot token for one active installation with its current repositories and app permissions. Allow narrower repository names and permission levels only. Permit listing effective repositories and revoking the current token. Expire tokens after the configured duration, at most one hour. Permission edits affect the next issue. Existing tokens retain their snapshot until expiry subject to FR-009, revocation and current repository coverage.
- **FR-014** Enforce the same limits across the REST API, Git over HTTP, large file transfers and package registry. Branch rules still apply. Repository admins can add bots installed on the owning account to push, merge and bypass allowlists. Listing never expands repository coverage or token permissions.
- **FR-015** With statuses and checks write permission, apps can publish commit statuses and check runs. Admins can require either before merge.
- **FR-016** Use existing OAuth2 authorization-code consent with app client credentials and registered callbacks. Ask on first use, allow refusal and revocation, and support renewal with a 30-day refresh token. Limit each action to current user rights and active installation permissions on covered repositories the user can read.
- **FR-017** Show the user and “via <app>” on delegated API commits, issues, comments, releases and reviews. Preserve attribution after access ends.

#### Events and operations

- **FR-018** Maintain one subscription and destination per app for push, create, delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events. Send one initial delivery per matching active installation with hooks enabled. Respect selection for repository events and member read permission for account membership events.
- **FR-019** Always report installation creation, deletion, suspension and repository additions or removals independently of subscriptions. Include installation ID and account alongside the usual repository webhook information. Sign deliveries with the app secret using HMAC-SHA256 in X-Gitea-Signature. Provide normal webhook retries, Recent deliveries with outcomes and owner redelivery.
- **FR-020** Provide documented programmatic equivalents for app identity, installation discovery, credential issue and revocation, repository listing, manifest exchange, personal and organization app management and organization installation management including selection and suspension. Publish updated interactive API documentation with the same authorization rules.
- **FR-021** Instance settings default to Apps enabled, personal registration allowed, 100 apps per owner, one-hour installation tokens, eight-hour delegated tokens and 1 MB logos. Disabling Apps stops app operations, access and deliveries without affecting existing OAuth2 applications. Disabling personal registration leaves organization registration available.
- **FR-022** Audit app creation, changed fields, deletion, key creation and deletion, installation creation, deletion, suspension, restoration, selection edits and token issuance. Record actor, time and target, plus installation, repository count and permissions for issuance. Exclude secrets. Report registered apps, active installations, hourly token issuance, delivery success rate and machine users deactivated after matching installations.

### Key Entities *(include if feature involves data)*

- **App and bot account** link one owner and integration configuration to a distinct author.
- **App key** identifies one independently removable signing credential.
- **Installation** records the target account, installer, selection and suspension state.
- **Installation token** represents a time-limited subset of one installation's access.
- **User authorization** links a consenting user to an app and its renewable delegated access.
- **Manifest and conversion code** describe proposed settings and a single opportunity to collect credentials.
- **Delivery** associates an event and installation with attempts and outcomes.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** By June 2027 design partners have deactivated at least 30% of their baseline machine users after installing matching apps.
- **SC-002** In partner trials at least 9 of 10 owners correctly identify accessible repositories and permitted actions from the review screen before installing.
- **SC-003** At least 9 of 10 developers with valid manifests complete registration with one confirmation, no field re-entry and no support.
- **SC-004** In every suspension trial the first subsequent protected action fails, no further ordinary event is sent and unrelated active installations continue operating.
- **SC-005** Across the acceptance scenarios all successful automated and delegated publications show the correct author, with no extra billed seats and zero successful out-of-scope actions.

## Assumptions

- G4 and the emergency-stop flow take precedence over PRD FR-7's job grace period. Already completed work remains. Restoring permits fresh tokens and resumes authorized delegated use. Suspended bot tokens stay revoked. Mandatory lifecycle notices are the sole delivery exception to installation suspension.
- For PRD FR-10, readability determines visibility. Writes also require the user's own write rights to avoid granting additional privileges through consent.
- The PRD specifies notification without renewed approval. Permission increases therefore apply on next issuance, and subscription changes apply to subsequent events. Visibility changes govern future installs. The first callback is the default installation return address.
- Internal logo hosts require instance approval. Diagnostic excerpts are limited to safe public text to protect private responses.
- Install counts are visible only to site administrators. Use a separate admin Apps page without a user-list filter. Ship basic check runs in 1.29 and defer annotations. Use “bot account” throughout.
- Dependencies include existing account ownership, repository permissions, branch protection, user consent, webhook delivery, notifications, avatar storage and audit facilities. Partners identify corresponding machine users before rollout. Trial thresholds are proposed acceptance targets.
- Scope is one instance. Marketplace, billing changes, app reviews, federation, hosting app code, replacing OAuth2 applications and fine-grained personal tokens are excluded.
