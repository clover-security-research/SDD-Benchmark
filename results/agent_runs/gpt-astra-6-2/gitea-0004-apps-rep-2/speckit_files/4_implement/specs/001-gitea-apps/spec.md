# Feature Specification: Gitea Apps

**Feature Branch**: Detached HEAD (no branch configured)  
**Created**: 2026-12-25  
**Status**: Draft  
**Input**: Gitea Apps PRD v0.7, targeting Gitea 1.29. Teams can replace shared machine-user credentials with an identifiable integration whose access each installing account controls.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Register an integration with its own identity (Priority: P1)

Priya registers ReleaseDesk in her personal settings or the settings of an organization she owns. She can hand over maintenance of an organization-owned app without sharing a personal token.

**Why this priority**: A durable, seat-free identity is the reason teams can retire a machine user.  
**Independent Test**: Register ReleaseDesk, inspect its identity, and rotate its signing key.

**Acceptance Scenarios**:

1. **Given** registration is enabled, **when** Priya saves a valid app, **then** she sees its App ID and client credentials, and Gitea identifies its bot as `releasedesk[bot]`.
2. **Given** two active keys, **when** Priya requests a third, **then** Gitea declines. After she deletes one, she can generate a replacement and authenticate with either remaining active key.

### User Story 2 - Approve, use and stop repository access (Priority: P1)

Marcus reviews ReleaseDesk's requested access and installs it on twelve repositories. On call, he can stop the integration for his organization in one action.

**Why this priority**: Installation is the owner's authorization boundary.  
**Independent Test**: Install a public app on selected repositories, create a release as its bot, then suspend it while its credential is still fresh.

**Acceptance Scenarios**:

1. **Given** a repository admin requests ReleaseDesk, **when** Marcus follows the notification, **then** he can review its permissions and events in plain language, select repositories and confirm. The app receives the installation ID at its registered callback.
2. **Given** release write access on twelve repositories, **when** the app narrows a credential to one, **then** it can publish there as its bot. The other eleven and repositories outside the installation are inaccessible with that credential.
3. **Given** installations at two organizations, **when** Marcus suspends his installation, **then** its next protected operation fails and ordinary events stop. The other organization can still use its installation. Uninstalling removes Marcus's installation from management and repository settings.

### User Story 3 - Cut a release as the signed-in engineer (Priority: P2)

Lena signs in to ReleaseDesk, authorizes it and publishes a release on a repository where she can create both the tag and the release.

**Why this priority**: Release history must identify the engineer who authorized the action.  
**Independent Test**: Authorize ReleaseDesk as a member with different roles on two installed repositories.

**Acceptance Scenarios**:

1. **Given** Lena and ReleaseDesk both have the required access, **when** she cuts a release, **then** the tag and release succeed and the release shows Lena with “via ReleaseDesk”.
2. **Given** Lena can only read the second repository, **when** she attempts the same operation there, **then** publication is denied. Revoking her authorization ends delegated access without disrupting the organization's bot.

### User Story 4 - Receive events and report required checks (Priority: P2)

Priya configures one destination for ReleaseDesk. A repository admin can require its check before merging.

**Why this priority**: Event-driven integrations must respect each owner's selection and branch rules.  
**Independent Test**: Generate pushes on a selected and an unselected repository and report a check on the selected one.

**Acceptance Scenarios**:

1. **Given** a push subscription, **when** both repositories receive pushes, **then** only the selected push appears in the app stream, signed and identified by installation. Priya can inspect and redeliver it.
2. **Given** a required app check, **when** the check fails, **then** ordinary merging is blocked. A successful check satisfies that requirement while other branch rules continue to apply.

### User Story 5 - Register from a vendor's website (Priority: P2)

Priya offers a Create on Gitea button so her internal tools team can review a complete registration in one step.

**Why this priority**: A manifest removes repeated manual configuration.  
**Independent Test**: Submit a manifest with a redirected logo, confirm the preview and redeem the result.

**Acceptance Scenarios**:

1. **Given** a valid manifest, **when** Priya previews it, **then** she sees the proposed owner, settings and locally served logo. Only confirmation creates the app.
2. **Given** successful confirmation, **when** the vendor redeems the returned code within ten minutes, **then** it receives the credentials once. A second exchange fails.
3. **Given** an unusable field, **when** the preview opens, **then** Priya sees the field, its safe submitted value and the reason she must correct it.

### User Story 6 - Review changes and oversee installations (Priority: P2)

Marcus tracks changes to his installation. Aditya can investigate an app and suspend it across the instance.

**Why this priority**: Owners and operators need visibility after installation.  
**Independent Test**: Change a permission, inspect the owner's notification, then suspend the app as site administrator.

**Acceptance Scenarios**:

1. **Given** an installed app, **when** Priya changes permissions or subscriptions, **then** each installation owner receives an in-app notice and email listing the differences, and the installation marks changed lines “Updated”.
2. **Given** installations on multiple accounts, **when** Aditya suspends the app, **then** every installation stops accepting access. An account owner cannot override the site suspension.

### Edge Cases

- A selected repository transferred away immediately leaves the original account's coverage. A newly created repository is included by an all-repositories installation and becomes available to newly issued credentials.
- A narrowing request naming an unselected repository or requesting higher permissions fails as a whole. An empty selection grants no repository access.
- An expired, previously exchanged or concurrently redeemed manifest code can never disclose credentials a second time. Abandoning a preview creates no app or bot.
- A disabled destination receives no deliveries. With delivery enabled, an owner still receives the suspension or deletion lifecycle event even though ordinary repository deliveries have stopped.
- A private app reached by a direct link still requires the owning account for installation.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001** — With Apps enabled, users may register personally when user registration is enabled. Only organization owners may register for their organization. Enforce the per-owner limit across manual and manifest creation. Only the owning user or owning organization's owners can manage registration, keys and delivery history.
- **FR-002** — Registration accepts name, homepage, description, logo upload, webhook URL, secret and active state, callback URLs, permissions, events and public/private visibility. Assign an instance-unique slug and a unique bot named `<slug>[bot]`. Reject name collisions without partial registration. The bot occupies zero seats and cannot sign in interactively.
- **FR-003** — Owners can generate up to two active RSA keys, download each private key once in PEM format and see each public key's SHA-256 fingerprint. Gitea retains only public key material after handoff. Deletion immediately invalidates authentication using that key.
- **FR-004** — Only an App JWT authenticates an app to inspect itself, list its installations, inspect one or issue an installation credential. Require RS256, an active fingerprint in `kid` belonging to the App ID in `iss`, a valid signature, and valid issue and expiry times at most ten minutes apart with 60 seconds of clock tolerance. Limit every operation to the authenticated app's installations.
- **FR-005** — Public apps appear in the directory and may be installed on one's own user account or an organization one owns. Private apps are installable only on their owning account. Before confirmation show the account, permissions, events and choice of all current and future repositories or explicit repositories owned by that account. Return the installation ID to the registered callback after confirmation.
- **FR-006** — Installation account owners can inspect, change selection, suspend, resume and uninstall. Repository settings show covering installations to repository admins and let them request an app from account owners. A request grants no access.
- **FR-007** — Every installation has read-only metadata. Contents, issues, pull requests, commit statuses and checks, releases, and packages each support none, read or write. Organization members supports none or read. Unrequested optional categories grant nothing.
- **FR-008** — An installation token acts as the bot within one installation. Capture the effective repository selection and permissions at issue. Allow further narrowing by repository names and permission category. App permission edits apply at next issue. Tokens expire after the configured lifetime, at most one hour. A token can list its reachable repositories and revoke itself.
- **FR-009** — Enforce the effective grant on REST, Git over HTTP, LFS and package access wherever a personal token is accepted. Accept the documented token authorization form on the API. Refuse operations that cannot be attributed to an authorized resource. Branch rules continue to apply.
- **FR-010** — Suspension, uninstall, removal of a repository and instance-wide suspension immediately deny subsequent affected operations, including with previously issued tokens. Block ordinary event delivery and redelivery outside current coverage. Resume permits fresh credentials and future events only where all relevant suspensions have been lifted.
- **FR-011** — Users may authorize an app through the existing OAuth2 authorization-code flow with its client credentials and a registered callback. Require individual consent before acting for a user. Support revocation and refresh, with an eight-hour default access lifetime and a 30-day refresh lifetime. Enforce current user rights, active installation coverage and app permissions for each action.
- **FR-012** — Attribute API-created commits, issues, comments, releases and reviews to the authorizing user with a “via <app>” badge. Show the bot as author for installation-token actions.
- **FR-013** — Deliver subscribed push, create, delete, pull request, pull request review, issues, issue comment, release, commit status, check run, repository and member events to one configured destination across installations. Scope repository events to selected repositories and account member events to the authorized organization and members permission.
- **FR-014** — Preserve the repository webhook payload shape and add the installation ID and account. Sign deliveries with the webhook secret using HMAC-SHA256 in X-Gitea-Signature. Provide recent deliveries, outcomes, existing webhook retry behavior and owner-initiated redelivery. Deliver installation created, deleted and suspended events and repository additions/removals independently of subscriptions.
- **FR-015** — Repository admins can select covered app bots for protected-branch push, merge and bypass allowlists. An allowlist entry requires current installation access. Apps with commit statuses and checks write access can publish statuses and check runs that admins can require before merge.
- **FR-016** — Signed-in registrants can submit a manifest from a developer website to personal or organization app settings. Preview name, homepage (url), description, logo_url, hook_attributes (url and active), redirect_url, callback_urls, public, default_permissions and default_events. Confirmation creates the registration and first key, then returns a single-use code at the declared, validated redirect. Within ten minutes the code alone can be exchanged for App ID, client credentials, webhook secret and private key.
- **FR-017** — Fetch a manifest logo at preview and an updated logo URL on owner edits. Accept approved internal artifact hosts and external image hosts under instance outbound access rules. Check each destination including up to five redirects, limit total fetch time to ten seconds and enforce the configured size limit. Serve a 256×256 copy from instance avatar storage so viewing it needs no contact with the source.
- **FR-018** — Show manifest errors beside their fields. For permitted logo fetches show available HTTP status, content type and up to the first 2 KB of safe response text as inert text. Omit sensitive or unsafe content and identify blocked destinations, timeout, oversize or invalid image without exposing private network responses.
- **FR-019** — App owners may edit permissions, events, visibility, webhook settings and logo. On permission or event changes, notify all installation owners by email and in-app with the differences and mark affected lines “Updated”. Increased access requires the installing owner's approval before use.
- **FR-020** — Expose the PRD §11 management operations in the published Swagger reference, including app identity and installation lookup, issuance, manifest conversion, accessible repositories, self-revocation, user and organization app management and organization installation, selection and suspension management. Apply the same ownership rules as the settings pages.
- **FR-021** — Site administrators can inspect apps and installation counts on a dedicated Apps page and suspend an app instance-wide. Instance-only [apps] settings default to ENABLED=true, ALLOW_USER_APPS=true, INSTALLATION_TOKEN_LIFETIME=1h, USER_TOKEN_LIFETIME=8h, MAX_APPS_PER_OWNER=100 and LOGO_MAX_SIZE=1MB. Disabling Apps stops app access, registration and ordinary deliveries. Existing OAuth2 applications continue to operate.
- **FR-022** — Record app creation, changed fields on update, deletion, key creation/deletion, installation creation/deletion/suspension/resumption, repository selection changes, site suspension and token issuance. For issuance record installation, repository count and permissions. Exclude secret values. Report registered apps, active installations, hourly issuance, delivery success rate and machine-user deactivations matched to installed replacements.

### Key Entities

| Entity | What it represents |
| --- | --- |
| App and bot account | One owner controls the registration, requested capabilities and event destination. One seat-free identity authors autonomous actions. |
| App key | One of at most two active signing identities for the same registration, identifiable by fingerprint. |
| Installation | One account's approval of an app, its capabilities, repository selection and suspension state. |
| Installation token | Expiring, optionally narrowed authority to act as the bot for one installation. |
| User authorization | A person's revocable consent for the app to act within their rights and an installation's grant. |
| Manifest and conversion code | Proposed registration settings and a short-lived, single-use credential handoff after confirmation. |
| Delivery | A signed event linked to an installation, with a delivery outcome visible to the app owner. |

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001** — By June 2027, design partners have deactivated at least 30% of their baseline machine users after installing matching replacement apps.
- **SC-002** — In acceptance trials, an owner can identify what ReleaseDesk may do from the install screen and select twelve repositories. All twelve permit the reviewed operation, and zero unselected repositories do.
- **SC-003** — One owner action stops the next protected operation and ordinary delivery for the affected installation, with zero interruptions to a second organization's installation.
- **SC-004** — A developer can register from a valid manifest with one confirmation, zero manually re-entered fields and exactly one successful credential handoff.
- **SC-005** — In a release trial, observers can identify both the engineer and the app on every delegated release, and distinguish every autonomous release by its bot author. Neither workflow requires a machine-user seat.

## Assumptions

- **Emergency cutoff** takes precedence over PRD FR-7's job grace period. An operation already completed stands. Each subsequent protected operation must honor suspension, even within the same job. Resumption requires newly issued installation tokens.
- **Delegation** uses the intersection of user and installation rights for each action. Repository readability alone in PRD FR-10 would let a read-only member publish as themselves. This decision follows the existing product model for acting on behalf of a user. [GitHub App user authorization](https://docs.github.com/en/apps/creating-github-apps/authenticating-with-a-github-app/authenticating-with-a-github-app-on-behalf-of-a-user)
- **Permission changes** that expand permissions or subscriptions remain pending per installation until its owner accepts. Existing approved work can continue. Permission reductions apply to new credentials immediately and expire from existing installation tokens within one hour. Subscription removals take effect immediately.
- **Visibility** governs discovery and new installs. Existing installations survive a public-to-private change until suspended or removed. App deletion ends access for all installations and preserves historical authorship.
- **Logo diagnostics** prioritize useful feedback within instance network and disclosure policy. Internal artifact servers require administrator authorization. Unsafe or confidential response excerpts are withheld even within the 2 KB limit.
- **Open product choices** are resolved for 1.29. Installation counts are visible only to site admins. Site administration uses a dedicated Apps page. Basic check runs ship with required-check support, with annotations deferred. The UI term is “bot account”. Scoped bot identity also has precedent in [GitLab project access tokens](https://docs.gitlab.com/user/project/settings/project_access_tokens/).
- **Dependencies and release boundary** include account ownership, repository access controls, OAuth2 consent, avatar storage, notifications, webhooks, branch protection and operator reporting. Apps run externally on a single instance. Marketplace billing and reviews, federation, app hosting, OAuth2 replacement and fine-grained personal tokens are outside 1.29 scope.
- **Adoption measurement** uses each design partner's starting machine-user inventory and partner-confirmed replacement matches. A replacement must be installed before the matched machine user's deactivation counts.
