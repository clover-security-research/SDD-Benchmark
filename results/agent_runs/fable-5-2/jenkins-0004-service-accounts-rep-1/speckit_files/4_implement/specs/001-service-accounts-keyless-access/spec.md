# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Service Accounts & Keyless Pipeline Access (v1.3, approved for build). Give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret."

## User Scenarios & Testing *(mandatory)*

Personas used below:

- **Jenkins administrator** — holds Overall/Administer. Registers identity providers, sets the controller-wide maximum token lifetime, sees every service account.
- **Folder owner** — a signed-in person holding Item/Configure on a folder. Manages that folder's service accounts.
- **Folder member** — a signed-in person holding Item/Read on a folder. Can look, cannot change.
- **CI pipeline (keyless)** — a GitHub Actions or GitLab CI job presenting the identity token its platform issued.
- **Script / tool** — a cron job, chat bot or similar using a static service-account token.

### User Story 1 - Create a least-privilege service account with a static token (Priority: P1)

Dana, who owns the `team-payments` folder, opens the folder's *Service accounts* tab, chooses *New*, names the account `deployer` and ticks Item/Read, Item/Build and Item/Cancel for her folder. She saves; the account appears as `team-payments/deployer`. She creates a static token named "cron" that expires in 30 days, copies the value shown once, and puts it in her script. The script can start and cancel jobs in `team-payments` and can do nothing else on the controller. No administrator was involved and no account was created in the security realm.

**Why this priority**: This is the core of the feature (goals G1 and G2). It replaces fake human bot accounts and over-powered API tokens on its own, even before keyless access exists.

**Independent Test**: With only this story built, a folder owner creates an account and a static token, then calls the remote API and CLI with it: permitted actions inside the folder succeed, every action outside the scope is refused.

**Acceptance Scenarios**:

1. **Given** a person with Item/Configure on `team-payments`, **When** they create a service account `deployer` with Item/Read, Item/Build, Item/Cancel, **Then** the account exists as `team-payments/deployer`, is listed on the folder's Service accounts tab, and no security-realm user was created.
2. **Given** a static token of that account, **When** it is used to start a job in `team-payments`, **Then** the build starts; **When** it is used to reconfigure that job, read a job in another folder, or perform any global action, **Then** the request is refused.
3. **Given** a folder owner who does not hold Item/Delete on the folder, **When** they try to save an account whose scope includes Item/Delete, **Then** saving fails and lists the permissions they lack.
4. **Given** a person with only Item/Read on the folder, **When** they try to create, edit, disable or delete an account, rule or static token, **Then** the request is refused.
5. **Given** a new static token, **When** the creation page is left, **Then** the token value can never be displayed again.
6. **Given** a static token past its expiry date, **When** it is used, **Then** it is rejected.
7. **Given** a service-account name already used in the folder, or an id equal to an existing user's id, **When** the owner saves, **Then** creation is refused with a clear message.

---

### User Story 2 - Keyless access from a CI pipeline (Priority: P1)

An administrator registers GitHub Actions as an identity provider (one click on a preset). Omar adds a trust rule to `team-payments/deployer`: provider GitHub Actions, Repository `brightline/payments-api`, Branch `main`. His workflow asks GitHub for an identity token whose audience is the controller's root URL, sends it to the exchange endpoint and receives a short-lived Jenkins token. The workflow starts the deploy job with that token. No Jenkins secret is stored in GitHub.

**Why this priority**: Removing long-lived Jenkins secrets from CI systems (goal G3) is the headline value of the release and the primary ask of two design partners.

**Independent Test**: With a registered provider and one rule, exchange a correctly signed identity token for a Jenkins token and use it to start a job; verify that tokens with a wrong signature, issuer, audience, expiry, repository or branch are refused.

**Acceptance Scenarios**:

1. **Given** a registered provider and a rule for provider GitHub Actions, repository `brightline/payments-api`, branch `main`, **When** a push-triggered run on `main` of that repository exchanges its identity token, **Then** the response contains a token, its expiry, the account id and the matched rule's name.
2. **Given** that token, **When** the pipeline starts a job within the account's scope, **Then** the build starts and is attributed to the account, provider, repository, branch, workflow and run.
3. **Given** an identity token that is expired, not yet valid, signed by an unknown key, unsigned, issued by an unregistered issuer, or whose audience is not the controller's root URL, **When** it is exchanged, **Then** no token is issued.
4. **Given** a valid identity token from a different repository or branch, **When** it is exchanged, **Then** the response is a refusal stating `no matching rule` and no token is issued.
5. **Given** no identity provider registered on the controller, **When** any exchange is attempted, **Then** it is refused.
6. **Given** a valid identity token that was already exchanged, **When** the same token is exchanged again while it is still valid, **Then** the exchange succeeds again.

---

### User Story 3 - Pull requests cannot use rules written for branches (Priority: P1)

Omar's rule for `main` must never serve code from a pull request. He adds a second rule that explicitly applies to pull requests: Event `pull_request`, Repository `brightline/payments-api`, *Limit to* Item/Read and Item/Build on `team-payments/pr-checks`, lifetime 30 minutes. Pull-request workflows receive a token that can start the PR check job and nothing else; they can never obtain a token through the `main` rule, even when the pull request targets `main`.

**Why this priority**: Without this guarantee (goal G4) keyless access is unsafe to turn on: anyone who can open a pull request could reach deploy jobs.

**Independent Test**: Exchange identity tokens for a pull-request run targeting `main` against an account with only a branch rule, then with a PR rule added; confirm the first is refused and the second yields a token limited to the PR rule's scope.

**Acceptance Scenarios**:

1. **Given** only a rule with Repository and Branch `main` (no Event), **When** a pull-request or merge-request run targeting `main` exchanges, **Then** the response is `no matching rule`.
2. **Given** a rule with a wildcard or empty Event, **When** a pull-request run exchanges, **Then** that rule does not match.
3. **Given** a rule with Event `pull_request` and Branch `main`, **When** a pull-request run targeting `main` exchanges, **Then** the rule matches; a pull-request run targeting `develop` does not match.
4. **Given** a token issued through a rule with *Limit to* Item/Read and Item/Build on `team-payments/pr-checks`, **When** it is used on any other item of the account's scope, **Then** the request is refused.
5. **Given** a full-scope token issued moments earlier through the `main` rule for the same account, **When** a pull-request run exchanges, **Then** it receives its own token carrying the PR rule's limited scope and lifetime, never the earlier token.

---

### User Story 4 - Turn a bot off or narrow it with immediate effect (Priority: P1)

The `jira-sync` integration is retired. Dana clicks *Disable* on `team-payments/jira-sync`. From that moment every token of that account — static tokens and tokens already obtained by exchange — is refused, and no new exchange succeeds. Likewise, when Dana removes a permission from an account's scope, deletes a trust rule, or revokes a static token, tokens already in circulation lose the corresponding access at once.

**Why this priority**: One-click shutdown (goal G5) is the response to a leaked token; today's median of six days to rotate is the problem being solved.

**Independent Test**: Obtain a static token and an exchanged token, disable the account, and verify both are refused on the next request; repeat for scope reduction, rule deletion and account deletion, including across a controller restart.

**Acceptance Scenarios**:

1. **Given** an account with a valid static token and a valid exchanged token, **When** the owner disables the account, **Then** the next request with either token is refused and new exchanges are refused.
2. **Given** a disabled account, **When** the owner re-enables it, **Then** its unexpired static tokens work again and new exchanges succeed; exchanged tokens issued before it was disabled stay invalid.
3. **Given** an exchanged token whose scope includes Item/Build, **When** the owner removes Item/Build from the account's scope, **Then** the next build request with that token is refused.
4. **Given** an exchanged token issued through a rule, **When** that rule is deleted or its conditions or *Limit to* are changed, **Then** the token is refused.
5. **Given** a deleted account, **When** a new account with the same name is created in the same folder, **Then** tokens of the old account do not work for the new one.
6. **Given** an account disabled before a controller restart, **When** the controller comes back, **Then** its tokens are still refused.

---

### User Story 5 - Debug a failing exchange without an administrator (Priority: P2)

A workflow gets `no matching rule`. Priya, a folder member, opens the account's *Exchange history*, finds the failed attempt, and sees what the identity token contained, how Jenkins interpreted it, and why each rule did not match. She clicks *Test again* on the entry (or pastes a fresh identity token into the *Rule tester*); after a folder owner adjusts the rule, she re-tests until it matches. No token is issued by testing.

**Why this priority**: Self-service debugging (goal G7) decides whether teams adopt keyless access or fall back to static tokens; it depends on Stories 1–3 existing.

**Independent Test**: Make a failing exchange, open the history as a member with only Item/Read, confirm the entry shows claims and per-rule reasons, and run the rule tester against it before and after a rule change.

**Acceptance Scenarios**:

1. **Given** a verified identity token that matched no rule, **When** a folder member opens the exchange history, **Then** the entry shows time, provider, result, the token's claims as received, the normalized values, and for each rule the condition that failed.
2. **Given** a history entry, **When** a folder member chooses to test it again, **Then** the tester shows which rule would now match, or why none does, and issues no token.
3. **Given** an identity token pasted into the rule tester, **When** it is expired or has a wrong audience, **Then** the tester reports that problem and still shows how the rules would evaluate.
4. **Given** any history entry or page of this feature, **When** it is viewed by anyone, **Then** no value is shown that could be used as a credential (neither identity tokens in replayable form nor Jenkins token values).
5. **Given** a person without Item/Read on the folder, or an anonymous visitor, **When** they request the Service accounts tab, an account page, the history or the tester, **Then** access is refused.

---

### User Story 6 - Reach a shared folder (Priority: P2)

`team-payments/deployer` must also start `platform/shared-deploy/k8s-rollout`, which the platform team owns. In the scope editor Dana clicks *Add folder*, picks `platform/shared-deploy` and ticks Item/Read and Item/Build — permissions she holds there herself. She cannot tick permissions she does not hold in that folder.

**Why this priority**: Nine of eleven design partners have a shared deploy or tools folder; without cross-folder grants they keep their old bot accounts.

**Independent Test**: As a user with Read and Build (but not Configure) on a second folder, add a grant for it; verify the token can build there, cannot configure there, and that a grant for a permission the user lacks there is refused.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Read and Item/Build on `platform/shared-deploy`, **When** she adds a grant with those permissions, **Then** saving succeeds and the account's tokens can start jobs there.
2. **Given** Dana does not hold Item/Configure on `platform/shared-deploy`, **When** she adds Item/Configure for that folder, **Then** saving fails and names the folder and permission she lacks.
3. **Given** a folder Dana cannot see, **When** she opens the folder picker or submits its name directly, **Then** it is not offered and the grant is refused without confirming the folder exists.
4. **Given** an item under a granted folder that Dana herself is not permitted to access, **When** the account's token requests it, **Then** the request is refused.
5. **Given** an owner of `platform/shared-deploy`, **When** they open that folder's Service accounts tab, **Then** they see the accounts from other folders that hold grants on it and can remove those grants.

---

### User Story 7 - One rule for a mirrored repository (Priority: P2)

Kestrel mirrors `kestrel/ledger` on GitHub and on its self-hosted GitLab. Sven writes one trust rule — Repository `kestrel/ledger`, Branch `main` — and selects both providers in it. Pipelines on both platforms get tokens through that single rule. A repository with the same name on any other registered provider does not.

**Why this priority**: Delivers "one rule per repository" for mirrored setups while keeping each rule bound to the platforms the team actually trusts.

**Independent Test**: With two registered providers selected in one rule and a third registered but not selected, exchange tokens from all three for the same repository name; the first two succeed, the third is refused.

**Acceptance Scenarios**:

1. **Given** a rule listing GitHub Actions and the company GitLab, **When** pipelines for `kestrel/ledger` on `main` exchange from either, **Then** both receive tokens through that rule.
2. **Given** the same rule and a third registered provider not listed in it, **When** a project named `kestrel/ledger` on that provider exchanges, **Then** the response is `no matching rule`.
3. **Given** the rule editor, **When** Sven types a repository name, **Then** the editor shows how that repository is written on each registered provider.

---

### User Story 8 - Administrator registers identity providers and sets limits (Priority: P2)

Under *Manage Jenkins » Security » Workload identity providers* an administrator adds the GitHub Actions or GitLab.com preset with one click, or adds a self-hosted GitLab or GitHub Enterprise Server issuer by display name, issuer URL and type. The administrator sets the controller-wide maximum token lifetime, sees every service account on the controller under *Manage Jenkins » Service Accounts*, and can switch the whole feature off.

**Why this priority**: Prerequisite for keyless access, but a one-time setup per controller.

**Independent Test**: Add a preset, confirm its signing keys are fetched; add an invalid issuer and confirm it is rejected; change the maximum lifetime and confirm rules cannot exceed it.

**Acceptance Scenarios**:

1. **Given** an administrator, **When** they add the GitHub Actions preset, **Then** the provider is saved and its signing keys are available for verification.
2. **Given** an issuer URL that is not secure (non-HTTPS), unreachable, already registered, or whose published metadata names a different issuer, **When** the administrator saves, **Then** the provider is rejected with the reason.
3. **Given** a controller maximum of 12 hours, **When** a folder owner sets a rule lifetime of 13 hours or 10 minutes, **Then** saving is refused (allowed range: 15 minutes to the maximum).
4. **Given** a non-administrator, **When** they open the provider page or the controller-wide account list, **Then** access is refused.
5. **Given** a provider is removed, **When** a pipeline of that provider exchanges, **Then** it is refused, and tokens previously issued through that provider are refused.

---

### User Story 9 - Long release and matrix fan-out (Priority: P3)

Sven's seven-hour release pipeline exchanges once at the start for a 12-hour token; the controller restarts at hour three for a plugin update and the pipeline keeps working with the same token. Another workflow fans out into 256 matrix jobs that each exchange within the same minute; all succeed, and the jobs of that one run share a token rather than producing 256.

**Why this priority**: Required for the design-partner rollout but builds on the exchange already working.

**Independent Test**: Issue a 12-hour token, restart the controller, use the token; fire 256 exchanges for one run within a minute and count successes and distinct tokens.

**Acceptance Scenarios**:

1. **Given** an exchanged token with remaining lifetime, **When** the controller restarts, **Then** the token still works afterwards.
2. **Given** 256 exchanges for one account from the same pipeline run within one minute, **When** they complete, **Then** all succeed.
3. **Given** a token already issued to a pipeline run with at least 10 minutes left, **When** another job of the same run exchanges through the same rule, **Then** it receives that same token; with less than 10 minutes left it receives a new one.
4. **Given** exchanges for the same account from a different run, repository, provider or rule, **When** they complete, **Then** each gets a token carrying its own identity and scope.

---

### User Story 10 - See what a bot did (Priority: P3)

Anyone looking at a build started by a service account sees which account started it and, for keyless access, which provider, repository, branch, workflow and run. Folder owners' changes to accounts, rules and tokens are recorded with who, what and when.

**Why this priority**: Attribution (goal G6) is valuable but not blocking for first use.

**Independent Test**: Start builds with a static and an exchanged token and read the build's cause; change an account and read its change history and the controller log.

**Acceptance Scenarios**:

1. **Given** a build started with an exchanged token, **When** the build page is viewed, **Then** the cause names the account, provider, repository, branch, workflow and run id taken from the verified identity token.
2. **Given** a build started with a static token, **When** the build page is viewed, **Then** the cause names the account.
3. **Given** a folder owner edits a scope, rule or token, **When** the account's change history is opened, **Then** it shows who made the change, what changed and when, and never a token value.

---

### User Story 11 - Migrate an existing bot user (Priority: P3)

Under *Manage Jenkins » Service Accounts » Import from user* an administrator picks an existing bot user and a folder. Jenkins proposes a scope from that user's current item permissions in the folder; the administrator reviews and saves. The old user is left untouched and its tokens are not copied.

**Why this priority**: Eases adoption; not needed for new bots.

**Independent Test**: Import a bot user that has Build and Read in a folder and Overall/Administer globally; the proposed scope contains only the item permissions.

**Acceptance Scenarios**:

1. **Given** a bot user with item permissions in a folder, **When** the administrator imports it, **Then** a service account is proposed with those item permissions only, and nothing is created until the administrator confirms.
2. **Given** the import is complete, **When** the old user is inspected, **Then** it is unchanged, and the page reminds the administrator to revoke its tokens once pipelines have moved.

---

### Edge Cases

- **Tag and other non-branch runs**: a run for a tag has no Branch value; a rule with a Branch condition does not match it. Generally, a rule condition that is set never matches a claim that is absent.
- **Pull-request-like events**: every event type in which a pipeline runs on behalf of a pull or merge request (including variants that run the target branch's workflow definition) is treated as a pull request for rule matching.
- **Repository name on the wrong platform**: someone registers `kestrel/ledger` on a registered provider the rule does not list — no match (Story 7).
- **Repository renamed, deleted and re-registered by someone else**: a rule can be pinned to the platform's permanent repository identifier where the platform provides one; a pinned rule does not match the re-registered repository.
- **Earlier, broader rule shadows a narrower one**: rules are evaluated in order and the first match wins; the editor shows the order and the tester shows which rule wins.
- **Folder renamed or moved**: its service accounts and the grants pointing at it follow the folder; ids are shown with the new path.
- **Folder deleted**: its service accounts are deleted and all their tokens stop working; grants that other accounts held on it lapse. A new folder later created with the same name inherits neither the accounts nor the grants.
- **Editor holds less than the account already has**: a folder owner who lacks some of an account's existing permissions can still narrow, disable or delete it and revoke tokens, but cannot add rules, create static tokens, re-enable it or widen it.
- **Creator loses access or leaves**: the account continues under the folder's ownership; the administrator overview shows creator and last use so stale accounts can be found.
- **Service-account token used to manage service accounts**: refused, even when the scope contains Item/Configure.
- **Security-realm identity with the same id as a service account**: sign-in under that id never yields the service account's identity or permissions.
- **Controller root URL not configured**: exchanges are refused (the expected audience is never taken from the incoming request).
- **Provider's keys cannot be refreshed**: the last known keys remain usable for at most 24 hours, then exchanges for that provider are refused until a refresh succeeds.
- **Unknown signing key id**: one key refresh is attempted, limited so that repeated requests cannot cause a stream of outbound fetches.
- **Flood of bogus exchange attempts for an account**: they cannot push genuine entries out of the account's history, cannot grow storage without bound, and do not prevent legitimate exchanges.
- **Administrator lowers the maximum lifetime**: rules above the new maximum issue tokens at the new maximum, and tokens older than the new maximum stop working.
- **Hostile text in claims** (branch, repository or workflow names containing markup or control characters): shown and logged as inert text.
- **Build runs as its triggering identity** (controller configured that way): the build has no more access than the token that started it.
- **Oversized or malformed exchange request**: refused without processing.

## Requirements *(mandatory)*

### Functional Requirements

#### Service accounts and scope

- **FR-001**: A folder owner MUST be able to create a service account in a folder without administrator involvement. Its id is `<folder full name>/<name>`; names are unique within the folder and restricted to a safe character set that excludes path separators.
- **FR-002**: A service account MUST be recorded as a non-human account on the controller. It has no password, cannot sign in interactively, cannot hold a UI session, never appears in the security realm, and can authenticate only with service-account tokens defined by this feature (no other per-user credential mechanism may be attached to it).
- **FR-003**: Service-account identities and human identities MUST never be confused: creating an account whose id equals an existing user id is refused, and a security-realm sign-in under an id equal to a service account's never obtains the service account's identity, permissions or settings.
- **FR-004**: A service account MUST have a scope: an ordered list of grants, each a folder and a set of item permissions. The first grant is always the account's own folder; further grants are added with *Add folder*.
- **FR-005**: The permissions offered MUST be exactly: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View when that permission exists on the controller. Global permissions MUST NOT be grantable by any means (UI, direct request or configuration-as-code).
- **FR-006**: Saving a scope MUST verify, **for each grant, in that grant's folder**, that the person saving holds every permission in the grant. Saving fails with the list of folders and permissions they lack. The same check applies to any action that widens what an account can do or who can act as it: adding or changing a trust rule (checked against the rule's effective scope), creating a static token, and re-enabling the account (both checked against the full scope).
- **FR-007**: The *Add folder* picker MUST list only folders the person can see, and a grant naming a folder they cannot see MUST be refused without revealing whether it exists.
- **FR-008**: A grant MUST NOT give a token access to any item below the grant's folder that the people who approved the grant were not themselves permitted to access with that permission (for example a sub-folder with its own narrower access rules).
- **FR-009**: Owners of a folder MUST be able to see every service account from other folders that holds a grant on their folder and to remove such grants.
- **FR-010**: A folder owner MUST be able to disable, re-enable and delete a service account. Narrowing a scope, disabling, deleting, deleting rules and revoking tokens are always available to folder owners and administrators, whatever their other permissions.
- **FR-011**: Managing service accounts, trust rules and static tokens MUST require a signed-in person with folder-owner rights (or an administrator). A request authenticated with a service-account token MUST NOT be able to create or change any service account, rule or token, including its own, nor alter its own account record.
- **FR-012**: Service accounts and grants MUST follow their folder when it is renamed or moved, MUST be removed when it is deleted, and MUST NOT attach to a different folder that later takes the same name.

#### Static tokens

- **FR-013**: Folder owners MUST be able to create named static tokens with a mandatory expiry of at most 90 days (default 30 days), and to revoke them individually. The value is shown once and stored only in a non-reversible form, with the same protection as user API tokens.
- **FR-014**: Static tokens MUST be usable like user API tokens: HTTP Basic with the service-account id as user name, or as a bearer token. Each token shows creation date, expiry, last use and use count.
- **FR-015**: A static token MUST carry the account's current scope at the moment of each request.

#### Identity providers

- **FR-016**: Administrators MUST be able to list, add and remove workload identity providers, each with a display name, an issuer URL and a type (GitHub Actions or GitLab CI) that selects how its claims are interpreted. One-click presets exist for GitHub Actions and GitLab.com; self-hosted GitLab and GitHub Enterprise Server issuers can be added. No provider is registered by default.
- **FR-017**: Issuer URLs MUST use HTTPS and be unique across providers. When a provider is saved its published metadata and signing keys are fetched; the provider is rejected if they cannot be fetched or the metadata names a different issuer. Keys are refreshed every hour, honouring the controller's proxy configuration; keys removed by the provider stop being trusted at the next successful refresh, and stale keys are trusted for no longer than 24 hours.
- **FR-018**: Administrators MUST be able to set the controller-wide maximum token lifetime (default 12 hours, range 15 minutes to 24 hours) and to switch the service-account feature off for the whole controller, which refuses all service-account tokens and exchanges while off.

#### Trust rules

- **FR-019**: A folder owner MUST be able to add, edit, reorder and delete named trust rules on a service account. A rule consists of: one or more registered providers it applies to (required), and conditions on Repository (required), Branch, Environment, Event and Workflow. Rule names are unique within the account.
- **FR-020**: A rule MUST only match identity tokens issued by a provider the rule lists. One rule may list several providers so that a mirrored repository needs a single rule.
- **FR-021**: Each condition is an exact value or a glob. A glob's `*` matches within one `/`-separated segment and `**` across segments; matching covers the whole value. Repository is compared case-insensitively, the others case-sensitively. Repository MUST begin with a literal owner or group segment (not a wildcard). Empty conditions are ignored; a set condition does not match an absent claim.
- **FR-022**: Normalized values MUST be derived per provider type as follows: Repository — the repository's full path on the platform; Branch — the branch the run is for, set only when the run is for a branch; Environment — the deployment environment; Event — what triggered the run, with merge-request and all pull-request-family events normalized to `pull_request`; Workflow — the workflow or pipeline definition file.
- **FR-023**: A run for a pull or merge request MUST match only rules whose Event condition is exactly `pull_request` (not empty, not a glob). In such rules the Branch condition is compared with the branch the pull request targets. In all other rules Branch is the branch the run's code comes from, never the target of a pull request.
- **FR-024**: A rule MAY be pinned to the platform's permanent repository identifier when the platform provides one; the history shows that identifier so it can be copied into the rule.
- **FR-025**: A rule MAY set *Limit to*: a subset of the account's scope (fewer folders, fewer permissions). *Limit to* can never exceed the account's scope; if the scope is later narrowed, tokens carry no more than what both allow.
- **FR-026**: A rule MUST set a token lifetime between 15 minutes and the controller maximum (default 1 hour).
- **FR-027**: The rule editor MUST show, next to Repository, how that repository name is written on each registered provider.

#### Token exchange

- **FR-028**: The controller MUST offer an exchange endpoint, `POST /service-accounts/exchange`, taking an account id and an identity token, usable without a session or anti-forgery token. Request size is bounded.
- **FR-029**: An identity token MUST be accepted only if: its issuer exactly equals a registered provider's issuer URL; its signature verifies against that provider's current keys using an asymmetric signature scheme (unsigned or shared-secret-signed tokens are refused); it carries an expiry and is within its validity period (clock tolerance of at most 60 seconds); and its audience equals the controller's configured root URL.
- **FR-030**: The account's rules MUST be evaluated in order and the first matching rule used. With no match the response is a refusal (403) with `no matching rule`.
- **FR-031**: A disabled, deleted or non-existent account MUST yield no token. Responses to the caller MUST NOT reveal per-rule reasons, and MUST NOT let an unverified caller distinguish a non-existent account from an existing one.
- **FR-032**: The same identity token MAY be exchanged repeatedly while it is valid.
- **FR-033**: A successful response MUST contain the token, its expiry time, the account id and the matched rule's name.
- **FR-034**: An exchange MAY return a previously issued token instead of a new one only when that token was issued for the same account, rule, provider, repository, ref and pipeline run, carries the same effective scope, is unaffected by any later change, and has at least 10 minutes left. In every other case a new token is issued. A caller never receives a token issued through a different rule or for a different run.
- **FR-035**: An exchanged token MUST carry: the account, the effective scope (the account's scope or the rule's *Limit to*), the rule, and the provider, repository, branch, workflow and run from the verified identity token. Token values MUST be tamper-evident and recognisable by a fixed prefix so secret scanners can detect them.
- **FR-036**: The exchange endpoint MUST limit abusive use (per caller and per account) without preventing 256 legitimate exchanges for one account within a minute.

#### Using and revoking tokens

- **FR-037**: Static and exchanged tokens MUST be accepted on every path that accepts API tokens today — remote API, build triggers, CLI over HTTP and WebSocket — and existing human API tokens and other authentication MUST behave exactly as before.
- **FR-038**: A request authenticated with a service-account token MUST be allowed only item actions covered by the token's scope: the item is in or below a grant's folder (subject to FR-008) and the permission is in that grant or implied by one in it. It additionally gets the minimal controller-level read needed for the remote API and CLI to work, limited to seeing the items its scope covers. Everything else — global permissions, agents, clouds, other users, items elsewhere — is refused. Administrators do not add service accounts to the authorization configuration.
- **FR-039**: On every request, a token MUST be refused if its account is disabled or deleted, the token is expired or revoked, the feature is off, or (for exchanged tokens) the rule or provider it was issued through has been deleted or changed in conditions or *Limit to*, or the token is older than the current controller maximum lifetime. An exchanged token's permissions are at most what both the token and the account's current scope allow.
- **FR-040**: Disabling, deleting, scope narrowing, rule deletion and token revocation MUST take effect on the next request, and MUST remain in effect across controller restarts. Folder owners can also revoke all of an account's exchanged tokens at once.
- **FR-041**: Exchanged tokens MUST remain valid across controller restarts until they expire or are invalidated.
- **FR-042**: Tokens of a deleted account MUST NOT become valid for a later account with the same id.
- **FR-043**: Builds started with a service-account token MUST record as their cause the account id and, for exchanged tokens, provider, repository, branch, workflow and run id — taken only from the verified identity token, never from request input.
- **FR-044**: Builds started by a service account follow the controller's existing build-authorization configuration. Where that configuration runs a build as its triggering identity, the build MUST have no more access than the triggering token.

#### Visibility, history and rule tester

- **FR-045**: Each service account MUST keep a history of its last 200 exchange attempts made with an identity token that a registered provider verifiably issued: time, provider, result, matched rule or the reason each rule did not match, normalized values, and the token's claims as received.
- **FR-046**: Identity tokens MUST NOT be stored or displayed in a form that can be presented again as a credential; Jenkins token values MUST NOT be stored in recoverable form, displayed after creation, or written to logs or history.
- **FR-047**: Attempts that fail verification (unknown issuer, bad signature, malformed token) MUST be recorded without token content, in a separate bounded list that cannot displace verified entries.
- **FR-048**: A history entry MUST be re-testable against the account's current rules directly from the history.
- **FR-049**: The rule tester MUST accept a pasted identity token or a history entry, verify it as an exchange would, report any validity problem, show which rule would match and why the others do not, and issue no token. A pasted token is not retained.
- **FR-050**: The Service accounts tab, account pages (scope, rules, active exchanged tokens as metadata only, last use), exchange history and rule tester MUST be available to signed-in people holding Item/Read on the folder, read-only. They are not available to anonymous visitors or to service-account tokens.
- **FR-051**: The folder tab MUST show per account: state (enabled/disabled), scope summary, number of rules and tokens, and last use.
- **FR-052**: Administrators MUST see all service accounts of the controller in one place, with folder, creator, creation date, state and last use, and can disable or delete any of them.
- **FR-053**: All values originating from identity tokens MUST be treated as untrusted text wherever they are displayed or logged.

#### Audit, metrics, configuration, migration

- **FR-054**: Every change to accounts, scopes, rules, tokens and providers MUST be recorded in the account's (or provider's) change history and in the controller log: who, what, when — without secret values.
- **FR-055**: The controller MUST notify its existing security-event listeners of each service-account authentication, log failed exchanges with their reason at a diagnostic level, and expose counts of exchanges by provider and result, active service accounts, and token authentications by type.
- **FR-056**: Providers, controller limits and per-folder service accounts (scope and rules) MUST be definable through configuration-as-code. Token values are never part of such configuration.
- **FR-057**: Administrators MUST be able to import an existing user as a new service account in a chosen folder, with a proposed scope derived from that user's item permissions there, reviewed before saving. The old user and its tokens are left untouched and nothing is copied from them.

### Key Entities *(include if feature involves data)*

- **Service account**: a non-human identity owned by one folder. Has a name, id (folder path + name), scope, trust rules, static tokens, enabled/disabled state, creator and creation time, change history.
- **Grant**: one folder plus a set of item permissions; a scope is an ordered list of grants, the first being the owning folder.
- **Static token**: a named, expiring secret of a service account; stored non-reversibly; has usage statistics.
- **Workload identity provider**: a trusted issuer of pipeline identity tokens, with display name, issuer URL, type and current signing keys. Controller-wide, administrator-managed.
- **Trust rule**: a named, ordered entry on a service account: providers, conditions on normalized claims, optional permanent repository identifier, optional *Limit to*, token lifetime.
- **Normalized claims**: Repository, Branch, Environment, Event, Workflow (plus whether the run is for a pull request and its target branch) derived from a provider's identity token.
- **Exchanged token**: a short-lived token issued for one account through one rule for one pipeline run, carrying effective scope and provenance.
- **Exchange history entry**: a record of one exchange attempt — time, provider, result, rule or per-rule reasons, normalized and received claims; never a reusable credential.
- **Service-account build cause**: the attribution attached to a build started by a service account.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner creates a working, scoped service account with a token in under 3 minutes without contacting an administrator (today's median: 3.5 working days).
- **SC-002**: In testing across the remote API, CLI and build triggers, 100% of actions outside a token's scope are refused, and no service-account token can perform any global or administrative action.
- **SC-003**: No person can, through any service-account operation, cause a token to perform an action on an item that they could not perform themselves at the time they approved it (verified by test cases for own-folder, shared-folder and restricted sub-folder grants).
- **SC-004**: A pipeline on GitHub Actions or GitLab CI can call Jenkins with no Jenkins secret stored on the CI platform.
- **SC-005**: 0 pull-request or merge-request runs obtain a token through a rule that does not explicitly apply to pull requests, across all supported event types of both platforms.
- **SC-006**: After an account is disabled, deleted or narrowed, or a rule deleted, the very next request with any affected token is refused — including after a controller restart.
- **SC-007**: 95% of exchanges complete in under 150 ms when provider keys are already known.
- **SC-008**: 256 exchanges for one account within one minute all succeed.
- **SC-009**: A controller serving 4,000 automated calls per minute with service-account tokens performs no persistent-storage read or write per token check.
- **SC-010**: A token issued for 12 hours keeps working after a controller restart during its lifetime.
- **SC-011**: A folder member with read access only can identify why an exchange failed, from the history and rule tester, in under 5 minutes without an administrator.
- **SC-012**: No page, log, history file or response other than the one-time creation/exchange response contains a value usable as a credential.
- **SC-013**: 100% of builds started by service accounts show the account, and for keyless access the provider, repository, branch, workflow and run.
- **SC-014**: Behaviour for human users and their existing API tokens is unchanged (existing authentication test suites pass unmodified).
- **SC-015**: Within 12 months of release, support tickets tagged `auth/bot-accounts` and `auth/token-leak` fall by at least half from the current 97 and 38.

## Assumptions

### Resolved open questions from the PRD

- **Usage display**: the folder tab shows "last used" only; no sparkline in the first release.
- **Bitbucket Pipelines**: not offered in the first release; provider types are GitHub Actions and GitLab CI.
- **Naming**: "service account" is the term used everywhere.
- **Migration helper**: does not offer to disable the old bot user; it shows a reminder to revoke that user's tokens.

### Decisions that depart from, or tighten, the PRD text

Each was needed to make the PRD's own goals (G2, G4, G5, G6) hold; nobody was available to confirm, so they are recorded here for review.

- **Scope check per grant folder (PRD §9)**: the PRD checks the saver's permissions only in the account's own folder, while the picker lists every folder the saver can see and tokens are not checked against the controller's authorization. Taken literally, anyone could grant a bot Item/Configure on a shared folder they can merely read. The check is therefore made in each grant's folder (FR-006), nested items the approver cannot access are excluded (FR-008), and target-folder owners can see and remove incoming grants (FR-009). Story S2 works unchanged because Dana holds Read and Build on the shared folder.
- **Re-check on rule, token and re-enable actions**: otherwise a folder owner with fewer permissions than an existing account could add a rule for their own repository or mint a static token and act with the account's wider scope (FR-006).
- **Service accounts cannot manage service accounts (FR-011)**: "folder owner" is defined by Item/Configure, which a scope may contain; without this a short-lived token could create a long-lived one or widen itself.
- **Rules name their providers (PRD FR-11, S4)**: a rule that applies to "whichever registered provider" would let anyone who can create a same-named repository on any other registered platform obtain tokens. A rule lists its providers; mirrored repositories still need only one rule (Story 7).
- **Pull-request Branch handling (PRD §7.3)**: mapping Branch to the pull request's target branch would make a `Repository + Branch main` rule (S3) match pull requests into `main`, contradicting G4. Pull-request runs match only rules with Event exactly `pull_request`; inside those rules Branch means the target branch, preserving "PRs into `main`" (FR-023).
- **Token reuse (PRD FR-18)**: "one live token per account" would hand a pull-request run the full-scope token just issued through the `main` rule, and attribute its builds to the wrong run. Reuse is limited to the same run, rule and scope (FR-034); matrix jobs of one run still share one token.
- **Current-state checks on every use (PRD §7.2, FR-5)**: a token validated only by its own signature and expiry could not be stopped for up to 24 hours, contradicting G5. Tokens are checked against the account's current state, scope and rule on each request (FR-039, FR-040), in a way that still meets the no-storage-access-per-call requirement (SC-009) and restart survival. How this is achieved is left to planning.
- **No replayable identity tokens in history (PRD FR-23, FR-25)**: identity tokens stay exchangeable while valid (FR-032), and the history is readable by every folder member; storing them "as received" would let any reader obtain the account's token, and would retain misdirected tokens meant for other services. History keeps the full claims and offers one-click re-test instead (FR-045–FR-049), which still gives Priya "what was sent and what it contained". Likewise the active-tokens panel shows metadata, not token values.
- **History limited to verified attempts**: the exchange endpoint is open to anyone; unverified attempts are kept separately and without content so they cannot flush real entries or plant content (FR-047).
- **Viewing requires a signed-in person**: Item/Read is sufficient (G7), but anonymous visitors and service-account tokens are excluded even where a folder is publicly readable (FR-050).
- **Caller-facing errors are generic**: `no matching rule` is returned as the PRD specifies; detailed reasons appear only in the history (FR-031).
- **Additions**: controller-wide off switch (FR-018), optional permanent-repository pin (FR-024), revoke-all for exchanged tokens (FR-040), static-token default expiry of 30 days and mandatory expiry (FR-013), bounded trust in stale provider keys (FR-017), abuse limiting on the exchange endpoint (FR-036).

### Other assumptions

- "Folder" means any item that contains other items, as provided by folder-style plugins; this repository (Jenkins core) has no folder type of its own, so the feature works with any such container and cannot be used at the controller's top level. Service accounts are never owned by the controller root.
- Credentials/View and configuration-as-code are provided by plugins; the feature offers them when present and does not depend on them.
- The controller's root URL is configured; without it keyless exchange is unavailable.
- Configuration-as-code is an administrator-level channel, so accounts defined through it are not subject to the "no more than you have" check, but are still limited to the offered item permissions.
- A folder rename or move changes the displayed id of its accounts; scripts using HTTP Basic with the old id as user name must be updated.
- The PRD's internal component names and token format (§7, §8) are treated as input for planning, not as requirements of this specification; delivery dates and milestones are likewise out of scope here.
- Non-goals of the PRD stand: no change to human users, the security realm or the authorization strategy for people; Jenkins does not issue identity tokens; no global permissions and no interactive sign-in for service accounts; no change to run-time build authorization.
