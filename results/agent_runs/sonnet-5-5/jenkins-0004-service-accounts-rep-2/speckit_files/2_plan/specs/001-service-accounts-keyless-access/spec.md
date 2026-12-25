# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts-keyless-access`

**Created**: 2026-12-24

**Status**: Draft

**Input**: User description: "PRD — Service Accounts & Keyless Pipeline Access (v1.3): folder-owned service accounts for bots and scripts, with tokens limited to a chosen scope, and keyless token exchange for GitHub Actions and GitLab CI pipelines using the OIDC ID token their platform already issues."

## Overview

Teams need non-human identities for their automation (deploy bots, release services, chat integrations) without filing an administrator ticket, and without a token that can do everything a fake "human" account can do. Pipelines on GitHub Actions and GitLab CI should call Jenkins with their platform's own short-lived identity instead of a long-lived secret stored in CI.

This feature adds:

- **Service accounts** owned by a folder, with an explicit **scope** (folders and permissions) that bounds everything a token for that account can do.
- **Static tokens** for scripts and tools that cannot present a platform identity.
- **Workload identity providers** (administrator-registered issuers: GitHub Actions, GitLab CI) whose identity tokens Jenkins accepts.
- **Trust rules** that decide which pipelines may act as which account, and with what narrowed scope and lifetime.
- **Token exchange**: a pipeline presents its platform identity token and receives a short-lived Jenkins token.
- **Exchange history and rule tester** so teams can debug failed exchanges themselves.
- **Attribution** of builds and changes to the account and, for keyless access, the originating provider, repository, branch and run.

Human users, the security realm and the authorization strategy for human users are unchanged.

## Clarifications

### Session 2026-12-24

No one was available to answer questions. The following decisions were made autonomously; each is also reflected in the requirements and Assumptions below. Items 1–8 resolve conflicts or gaps found inside the source document; items 9–12 resolve its open questions.

- Q: The default rule form (Repository + Branch `main`) would also match pull-request runs, because a pull-request run is recognised by the branch it targets. Does that contradict "pull requests can't deploy"? → A: Yes. The goal wins: a run triggered by a pull request, merge request or equivalent is matched only by rules whose Event condition explicitly names a pull-request event. Rules with no Event condition never match such runs (FR-020).
- Q: Reusing one live exchanged token per account could hand a PR run the full-scope token minted for `main`, or hand a `main` run a narrower token with wrong attribution. → A: A live token is reused only when the same rule, effective scope and originating identity (provider, repository, branch, run) would be issued; otherwise a new token is minted. Matrix fan-out within one run still collapses to one token (FR-027).
- Q: The source says saving checks the saver's permissions "in the account's folder" only, but scopes can include other folders. → A: The saver must hold every permission being granted in every folder of the scope, not just the owning folder (FR-008). Otherwise a folder owner could grant a bot rights over a shared folder that they themselves lack.
- Q: Exchanged tokens are self-contained and valid for up to 24 hours, yet disabling, scope reduction and rule deletion must take effect immediately. → A: Observable behaviour is specified: at every use, a token's effective permissions are the intersection of what it carries and the account's current scope; it stops working at once if the account is disabled or deleted, or if the rule it was issued through is deleted or no longer matches the token's origin (FR-013, FR-014, FR-028).
- Q: Exchange history stores the ID token as received and every folder member can read the history; a still-valid ID token would let a read-only member obtain tokens that a rule intends only for a specific pipeline. → A: Until a stored ID token expires, its raw value is shown only to people who can manage the account; read-only members see the claims and reasons and can re-test the entry from the history without seeing the raw token. After expiry the raw value is visible to everyone who can see the history (FR-034).
- Q: The exchange endpoint is unauthenticated and the caller chooses the account; recording every attempt would let anyone flood or evict an account's history and trigger repeated key fetches. → A: Only attempts whose signature verified against a registered provider are written to history; other failures are counted and logged only. Key refresh after an unknown key id is rate-limited. Failure responses do not reveal whether an account exists (FR-016, FR-025).
- Q: One rule applies to every registered provider, but a same-named repository or group may exist on a different platform under someone else's control. → A: Rules apply to all registered providers by default (needed for mirrors), but the rule author must see this and may restrict a rule to chosen providers (FR-021). The residual risk is recorded in Assumptions.
- Q: Tag runs, `pull_request_target`, and GitLab merge-request pipelines are not covered by the source claim table. → A: Tag runs have an empty Branch and cannot match a Branch condition; `pull_request_target` and merge-request events are treated as pull-request events (FR-019, FR-020).
- Q: Should the usage view show a sparkline? → A: No; show "last used" only in this release.
- Q: Bitbucket Pipelines as a third provider type? → A: No; GitHub Actions and GitLab CI only. Other provider types are future work.
- Q: Naming? → A: "Service account", as used in the source document.
- Q: Should the import helper offer to disable the old bot user? → A: No; the old user is left untouched. Disabling remains a separate, manual action by an administrator.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Folder owner creates a scoped service account and static token (Priority: P1)

Dana owns `team-payments/`. She opens the folder's Service accounts tab, creates `deployer`, and chooses Read, Build and Cancel for the folder. She then adds a second folder, `platform/shared-deploy`, with Read and Build. She creates a static token valid for 30 days and puts it in a script. The script can start the permitted jobs and nothing else.

**Why this priority**: This is the minimum viable slice: self-service, least-privilege bot identities with no administrator ticket. It delivers value even if no identity provider is ever registered.

**Independent Test**: Create an account with a two-folder scope and a static token; use the token against jobs inside the scope, outside the scope, and for configuration changes; verify only in-scope permitted actions succeed.

**Acceptance Scenarios**:

1. **Given** a user with owner rights on `team-payments/`, **When** they create an account named `deployer` with Read, Build and Cancel, **Then** an account with id `team-payments/deployer` exists, shows no password or sign-in option, and does not appear in the security realm.
2. **Given** that account with an added grant for `platform/shared-deploy` (Read, Build), **When** its static token starts `platform/shared-deploy/k8s-rollout`, **Then** the build starts.
3. **Given** the same token, **When** it tries to reconfigure a job in `team-payments/` or read a job in an unrelated folder, **Then** the request is refused or the item is not visible.
4. **Given** a static token, **When** it is used as HTTP Basic (account id as user name) or as a Bearer token, **Then** both work on the remote API, build triggers and the command-line interface over HTTP and WebSocket.
5. **Given** a newly created static token, **When** creation completes, **Then** its value is shown exactly once and never again; the token has a name and an expiry no later than 90 days from creation.
6. **Given** a user who lacks Configure in `team-payments/` (or lacks Build in `platform/shared-deploy`), **When** they try to save an account granting those permissions, **Then** saving fails and lists the permissions they lack.
7. **Given** a person with Read-only access to the folder, **When** they open the Service accounts tab, **Then** they see the accounts, scopes, rules and history but cannot create, edit, disable, delete or create tokens.

---

### User Story 2 - Keyless access from GitHub Actions (Priority: P2)

An administrator registers the GitHub Actions provider (one click). Omar adds a trust rule to `team-payments/deployer`: Repository `brightline/payments-api`, Branch `main`. His workflow requests an ID token whose audience is the controller's root URL, exchanges it, and starts the deploy job with the returned token. No static Jenkins secret is stored in CI.

**Why this priority**: The headline value of the feature: removing static secrets from CI. It depends on Story 1 (accounts and scope).

**Independent Test**: Register the provider, add one rule, present a valid GitHub-style ID token and verify a token is returned, works within scope, and stops working at expiry.

**Acceptance Scenarios**:

1. **Given** a registered GitHub provider and a rule for `brightline/payments-api` on `main`, **When** a valid ID token from a push to `main` of that repository is exchanged for `team-payments/deployer`, **Then** the response contains a token, its expiry, the account id and the name of the matched rule.
2. **Given** a token with the wrong audience, an expired token, a token not yet valid, a bad signature, or an issuer that is not registered, **When** it is exchanged, **Then** the exchange is refused and no token is issued.
3. **Given** a valid token for a different repository or branch, **When** exchanged, **Then** the response is 403 "no matching rule".
4. **Given** an exchange that succeeded, **When** the same ID token is exchanged again while still valid (re-run step, retry after network error), **Then** it succeeds again.
5. **Given** a token returned by the exchange, **When** it is used, **Then** the build records the account, provider, repository, branch, workflow and run id that started it.
6. **Given** a disabled account, **When** a valid ID token is exchanged for it, **Then** the exchange is refused.

---

### User Story 3 - Pull requests cannot reach deploy permissions (Priority: P2)

Omar adds a second rule: Event `pull_request`, Repository `brightline/payments-api`, limited to Read and Build on `team-payments/pr-checks`, lifetime 30 minutes. Pull-request workflows can start the PR check job and nothing else. The `main` rule never serves pull-request code.

**Why this priority**: A security-critical goal; without it, keyless access would let any contributor's PR obtain deploy rights.

**Independent Test**: With only a `main` rule present, exchange a pull-request ID token targeting `main` and confirm refusal; add the PR rule and confirm the token carries only the narrowed scope and lifetime.

**Acceptance Scenarios**:

1. **Given** only the rule "Repository X, Branch main" (no Event condition), **When** an ID token from a pull request targeting `main` is exchanged, **Then** the response is 403 "no matching rule".
2. **Given** the additional rule with Event `pull_request` and a Limit to, **When** that pull request's token is exchanged, **Then** the issued token can only Read and Build in `team-payments/pr-checks`, expires in 30 minutes, and is refused for everything else including `main`-rule scope.
3. **Given** a rule whose Event is a wildcard, **When** a pull-request token is exchanged, **Then** the wildcard does not count as explicitly naming pull requests and the rule does not match.
4. **Given** a `pull_request_target` run or a GitLab merge-request pipeline, **When** exchanged, **Then** it is treated as a pull-request event under the same rule.
5. **Given** a run on a tag, **When** exchanged against a rule with any Branch condition (including a wildcard), **Then** the rule does not match because tag runs have no branch.

---

### User Story 4 - One rule for mirrored repositories on GitHub and GitLab (Priority: P3)

Sven mirrors `kestrel/ledger` on GitHub and on a self-hosted GitLab. He registers both providers and writes one rule, Repository `kestrel/ledger`, Branch `main`. Pipelines on both platforms obtain tokens. While editing the rule he sees how the repository name is written on each registered provider.

**Why this priority**: Important to multi-platform teams, but the feature works for single-platform teams without it.

**Independent Test**: Register both provider types, add one rule, exchange a GitHub-style and a GitLab-style token for the same repository, verify both match.

**Acceptance Scenarios**:

1. **Given** GitHub and GitLab providers and one rule, **When** each platform's valid token is exchanged, **Then** both receive a token via that rule.
2. **Given** a rule restricted to the GitLab provider, **When** a GitHub token for the same repository name is exchanged, **Then** it does not match.
3. **Given** a rule with no provider restriction, **When** viewing it, **Then** the rule editor and rule display state plainly that it applies to every registered provider.
4. **Given** a GitLab project in a subgroup, **When** exchanged, **Then** its full group/subgroup/project path is used as the repository.

---

### User Story 5 - Team debugs a failing exchange without an administrator (Priority: P2)

A workflow gets "403 no matching rule". Priya, a folder member with read access, opens the account's Exchange history, finds the failed entry, sees the claims Jenkins received and why each rule did not match, tests the entry in the Rule tester, and tells the folder owner (or edits the rule herself if she owns it) until it matches.

**Why this priority**: Without it, every keyless misconfiguration becomes an administrator ticket.

**Independent Test**: Produce a failed exchange, then verify that a read-only member can find the entry, see per-rule reasons and normalized and raw claims, and re-test it after a rule change, without being able to change anything.

**Acceptance Scenarios**:

1. **Given** a failed exchange with a verified signature, **When** a folder member opens the history, **Then** the entry shows time, provider, result, normalized claims, raw claims and, per rule, why it did not match.
2. **Given** an entry whose ID token has not expired, **When** a read-only member views it, **Then** the raw token is not shown, but they can re-test that entry in the Rule tester; a person who can manage the account sees the raw token.
3. **Given** an entry whose ID token has expired, **When** anyone who can see the history views it, **Then** the raw token is shown.
4. **Given** a valid ID token pasted into the Rule tester, **When** tested, **Then** it is verified exactly as in a real exchange and shows which rule would match, without issuing a token or changing the history of issued tokens.
5. **Given** more than 200 recorded attempts, **When** a new one arrives, **Then** only the latest 200 are kept.
6. **Given** a request whose signature does not verify against a registered provider, **When** it fails, **Then** it is counted and logged but not added to the account's history.

---

### User Story 6 - Disable or change a bot and it takes effect immediately (Priority: P2)

Dana clicks Disable on `jira-sync`. All its static and exchanged tokens stop working at once. Removing a permission from a scope, or deleting a trust rule, takes effect for tokens already issued.

**Why this priority**: Fast containment is a core security promise and the answer to leaked tokens.

**Independent Test**: Issue tokens, change the account, and verify the very next request with each previously issued token reflects the change.

**Acceptance Scenarios**:

1. **Given** a disabled account, **When** a static or exchanged token is used, **Then** the request is rejected as unauthenticated; re-enabling restores unexpired tokens.
2. **Given** a still-valid exchanged token, **When** a permission is removed from the account's scope, **Then** the next request with the token no longer has that permission.
3. **Given** a still-valid exchanged token, **When** the rule it was issued through is deleted, **Then** the token stops working.
4. **Given** a deleted account, **When** an account with the same id is later created, **Then** tokens issued for the earlier account do not work for the new one.
5. **Given** a static token that is revoked, **When** used, **Then** it is rejected.

---

### User Story 7 - Long releases and large matrices (Priority: P3)

Sven's release runs for 7 hours and fans out into 256 matrix jobs that each exchange within a minute. A 12-hour token is issued; the controller restarts at hour three and the pipeline keeps working. Matrix jobs from the same run share one token rather than minting 256.

**Why this priority**: Needed for design-partner production use, but the basic exchange works without it.

**Independent Test**: Exchange 256 times for one run within a minute; restart the controller; use the token.

**Acceptance Scenarios**:

1. **Given** a rule with a 12-hour lifetime, **When** a pipeline exchanges at the start, **Then** its token remains valid for 12 hours, including across a controller restart.
2. **Given** 256 exchanges within one minute for the same account, rule and run, **When** all complete, **Then** all succeed and receive the same live token while it has at least 10 minutes left.
3. **Given** the live token has less than 10 minutes left, **When** an exchange arrives, **Then** a new token is issued and becomes the one reused thereafter.
4. **Given** a live token issued for a `main` rule, **When** an exchange arrives that matches a different rule or a different origin (repository, branch, run), **Then** a new token with that rule's scope, lifetime and attribution is issued, not the existing one.

---

### User Story 8 - Administrator registers providers and sets limits (Priority: P3)

An administrator opens Workload identity providers, adds the GitHub Actions and GitLab.com presets (and a self-hosted GitLab), and sets the controller-wide maximum token lifetime. They can see every service account on the controller in one list.

**Why this priority**: A one-time setup prerequisite for Stories 2–4, 7.

**Independent Test**: Add a preset provider and a self-hosted one; verify key retrieval on save and hourly refresh; change the maximum lifetime and verify its effect.

**Acceptance Scenarios**:

1. **Given** a new controller, **When** the feature is present, **Then** no providers are registered until an administrator adds one.
2. **Given** a provider is saved, **When** saving completes, **Then** Jenkins has retrieved its discovery information and signing keys (through the configured HTTP proxy) and reports clearly if it could not.
3. **Given** a registered provider, **Then** its keys are refreshed hourly; on an unknown key id a single refresh is attempted, rate-limited so repeated bad requests cannot cause repeated outbound fetches.
4. **Given** the maximum lifetime lowered below a rule's lifetime or below the lifetime of already-issued tokens, **When** next used, **Then** new tokens honour the lower maximum and existing tokens are not valid past it.
5. **Given** two providers with the same issuer URL, **When** saving, **Then** it is refused.

---

### User Story 9 - Import an existing bot user (Priority: P3)

An administrator picks an existing bot user and a target folder; the import proposes a scope based on that user's current permissions in the folder, limited to permissions the feature offers. The old user is left untouched.

**Why this priority**: Eases migration; not required for new setups.

**Independent Test**: Import a user with known permissions and compare the proposed scope.

**Acceptance Scenarios**:

1. **Given** a user with Read/Build in a folder, **When** imported, **Then** a service account is proposed with exactly those offered permissions, which the administrator can edit before saving.
2. **Given** the user has global or unoffered permissions, **When** imported, **Then** those are omitted and the omission is shown.
3. **Given** the import completes, **Then** the original user, its tokens and permissions are unchanged.

---

### Edge Cases

- **Name collisions**: A name already used in the folder is rejected. An account id never authenticates as, or is shadowed by, a security-realm user with the same name.
- **Folder deleted**: Its service accounts, their tokens and history are removed and no longer authenticate.
- **Folder renamed or moved**: Accounts follow the folder and take its new full name as their id; credentials using the old id (static-token user name, exchange requests) stop working until updated.
- **Scope folder deleted or renamed**: A grant for a folder that no longer exists grants nothing and is flagged in the scope editor.
- **Rule lifetime above the maximum**: Cannot be saved; if the controller maximum is later lowered, lifetimes are capped at the new maximum.
- **Rule without Repository**, or with a lifetime below 15 minutes: refused with a clear message.
- **Limit to that is not a subset of the account's scope**: refused.
- **Multi-valued audience**: Accepted only if the controller root URL is one of the values.
- **Provider unreachable at save or refresh**: Existing keys keep working; a visible warning is shown to administrators.
- **Account named in the exchange does not exist, or is disabled**: Same externally visible refusal as other failures, without confirming existence.
- **Rule order**: Rules are evaluated in order; the first full match wins, even if a later rule would be broader or narrower.
- **Rules saved while exchanges are in flight**: Each exchange sees either the old or the new rule list, never a mixture.
- **Credentials plugin absent**: Credentials/View is not offered.
- **Security**: ID tokens and Jenkins tokens never appear in logs at any level; the rules cannot match on claims the provider mapping does not normalize.
- **Repository name case**: Repository names are compared case-insensitively on both providers; branch names are compared exactly.

## Requirements *(mandatory)*

### Functional Requirements

**Service accounts**

- **FR-001**: A folder owner MUST be able to create a service account inside their folder. Its id is `<folder full name>/<name>`; names are unique within a folder.
- **FR-002**: A service account MUST have no password, MUST NOT be able to sign in interactively, and MUST NOT appear in the security realm or require an authorization-matrix entry.
- **FR-003**: A service account MUST have a scope: an ordered list of grants, each a folder plus a set of permissions. The first grant is always the account's own folder; further grants are added by picking any folder the editor can see.
- **FR-004**: The scope editor MUST offer only these permissions: Item/Read, Item/Discover, Item/Build, Item/Cancel, Item/Workspace, Item/Configure, Item/Create, Item/Delete, Run/Update, Run/Delete, Run/Replay, Run/Artifacts, and Credentials/View when the Credentials capability is installed. Global permissions MUST NOT be offerable or grantable.
- **FR-005**: A folder owner MUST be able to disable, re-enable and delete an account. Administrators MUST be able to do so in every folder.
- **FR-006**: Folder owners are those with Configure permission on the folder. Everyone with Read permission on the folder MUST be able to view its Service accounts tab, accounts, scopes, rules, exchange history and rule tester; only owners may create, edit, disable, delete accounts, rules and static tokens.
- **FR-007**: Administrators MUST see all service accounts on the controller in one list.
- **FR-008**: Saving an account's scope MUST fail, listing the missing permissions, if the saver does not themselves hold every permission being granted in every folder of the scope.
- **FR-009**: Changes to accounts, rules and tokens MUST be recorded in the account's change log and in the controller log (who, what, when).

**Static tokens**

- **FR-010**: A folder owner MUST be able to create and revoke named static tokens with an expiry of at most 90 days; the value is shown once and stored only in hashed form; per-token usage statistics (including last used) are shown.
- **FR-011**: Static tokens MUST work wherever user API tokens work today (Basic with the account id as user name, or Bearer) and carry the account's current scope.

**Scope enforcement**

- **FR-012**: A request authenticated as a service account MUST see and do only what its effective scope allows: permission on an item is granted only if the item is in or below a grant's folder and the permission is in, or implied by, that grant. The controller's authorization strategy for human users is not consulted. Overall/Read is granted so the remote API and command-line interface work. No other global permission is ever granted.
- **FR-013**: Effective scope MUST be re-evaluated against the account's current scope on every request; reducing a scope takes effect for already-issued tokens at once.
- **FR-014**: Disabling or deleting an account MUST immediately reject all of its static and exchanged tokens.

**Identity providers**

- **FR-015**: Administrators MUST be able to register providers, each with a display name, issuer URL and a type (GitHub Actions or GitLab CI) selecting its claim mapping. Presets for GitHub Actions and GitLab.com are one click; self-hosted GitLab and GitHub Enterprise Server issuers can be added. Issuer URLs are unique.
- **FR-016**: On save, Jenkins MUST retrieve the provider's discovery information and signing keys, and thereafter refresh them hourly, using the controller's configured HTTP proxy. After an unknown key id it MUST refresh once, rate-limited.
- **FR-017**: The controller-wide maximum token lifetime MUST be administrator-configurable (default 12 hours, range 15 minutes to 24 hours).

**Trust rules**

- **FR-018**: A folder owner MUST be able to add ordered trust rules to an account. A rule has conditions on five normalized claims — Repository, Branch, Environment, Event, Workflow — each an exact value or a glob; empty conditions are ignored; Repository is mandatory.
- **FR-019**: Normalization MUST follow these mappings:

  | Normalized claim | GitHub Actions | GitLab CI |
  |---|---|---|
  | Repository | repository (`owner/repo`) | project path (`group/subgroup/project`) |
  | Branch | target branch if set, otherwise the branch ref without its prefix; empty for tag or other non-branch refs | ref, only when the ref type is branch |
  | Environment | environment | environment |
  | Event | event name | pipeline source (merge-request events become `pull_request`) |
  | Workflow | workflow file path (without ref) | CI config path (without ref) |

- **FR-020**: Runs triggered by a pull request, merge request or equivalent (`pull_request`, `pull_request_target`, merge-request events) MUST be matched only by rules whose Event condition explicitly names a pull-request event; a rule with no Event condition, or a wildcard Event, never matches such runs.
- **FR-021**: By default a rule applies to every registered provider; the editor MUST say so, show next to Repository how the name is written on each registered provider, and allow the owner to restrict the rule to chosen providers.
- **FR-022**: A rule MAY set Limit to — a subset of the account's scope (fewer permissions and/or folders). Without it, tokens carry the account's full scope. Limit to MUST be a subset of the scope at save time and at use time (it can never exceed the account's current scope).
- **FR-023**: A rule sets a token lifetime between 15 minutes and the controller maximum (default 1 hour).

**Token exchange**

- **FR-024**: An unauthenticated, session-less, crumb-free JSON endpoint MUST accept an account id and an ID token. It MUST find the provider by issuer, verify signature, expiry, not-before and that the audience equals (or includes) the controller's root URL, normalize claims, reject if the account is disabled, and evaluate rules in order; the first rule whose conditions all match is used; none gives 403 "no matching rule".
- **FR-025**: Failure responses MUST NOT reveal whether the named account exists. Only attempts that passed signature verification against a registered provider are recorded in the account's history; other failures are counted and logged.
- **FR-026**: The same ID token MAY be exchanged repeatedly while valid.
- **FR-027**: Exchange MUST reuse a live token only if it was issued through the same rule with the same effective scope and the same provider, repository, branch and run, and has at least 10 minutes left; otherwise it MUST mint a new one and make it current.
- **FR-028**: Success responses MUST contain the token, its expiry, the account id and the matched rule name. An exchanged token MUST remain valid across controller restarts, MUST cease to be valid when its expiry passes, when the account is disabled/deleted, or when its issuing rule is deleted; it MUST never outlive the controller maximum lifetime.

**Using tokens and attribution**

- **FR-029**: Exchanged and static tokens MUST be accepted on every path that accepts API tokens today: remote API, build triggers, and the command-line interface over HTTP and WebSocket.
- **FR-030**: Builds started by a service account MUST record a cause naming the account and, for exchanged tokens, the provider, repository, branch, workflow and run id. Builds run under the controller's existing build-authorization configuration, exactly as when started by a user.
- **FR-031**: Every service-account authentication MUST fire the standard security-listener authentication event.

**History and tester**

- **FR-032**: Each account MUST keep its last 200 verified exchange attempts: time, provider, result, matched rule or per-rule non-match reasons, normalized claims, raw claims, and the ID token as received.
- **FR-033**: A Rule tester MUST verify a supplied ID token as in a real exchange, report which rule would match and why others do not, and issue nothing. It MUST also be able to re-test a history entry.
- **FR-034**: While a stored ID token is unexpired, its raw value MUST be shown only to people who can manage the account; others see claims and reasons and can re-test the entry. After expiry, it may be shown to everyone who can see the history.

**Configuration and operations**

- **FR-035**: Providers and service accounts MUST be configurable as code (providers at the controller level; accounts per folder).
- **FR-036**: An administrator import helper MUST create an account in a chosen folder from an existing user, proposing a scope from that user's current offered permissions in the folder, leaving the old user untouched. The same permission-holding check as FR-008 applies to the importer.
- **FR-037**: The feature MUST be available from its first release with no providers registered until an administrator adds one.
- **FR-038**: Counters MUST be kept for exchanges (by provider and result), active service accounts and token authentications by type. Failed exchanges are logged with their reason; token values are never logged.

### Key Entities

- **Service account**: A folder-owned non-human identity with id `<folder>/<name>`; has a scope, trust rules, an enabled/disabled state, static tokens, creator and creation time, a change log.
- **Scope / grant**: An ordered list of (folder, permissions) pairs; the first is the owning folder.
- **Static token**: A named, expiring, revocable secret with usage statistics, bound to one account.
- **Exchanged token**: A short-lived token issued for one account through one rule, carrying an effective scope, rule name, and originating provider, repository, branch and run, valid until its expiry.
- **Workload identity provider**: A registered issuer (display name, issuer URL, type) with cached signing keys.
- **Trust rule**: Ordered conditions on normalized claims, optional provider restriction, optional Limit to, and a lifetime.
- **Normalized claims**: The five provider-independent facts a rule can test.
- **Exchange history entry**: One verified exchange attempt with its result, reasons and claims.
- **Controller settings**: Maximum token lifetime.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a working scoped bot with a token in under 5 minutes, without involving an administrator (versus a median 3.5 working days today).
- **SC-002**: In acceptance testing, 100% of requests made with a service-account token outside its scope (other folders, global actions, configuration changes not granted) are refused.
- **SC-003**: A pipeline with a valid platform identity obtains a usable Jenkins token with no Jenkins secret stored in CI; for design partners' GitHub Actions and GitLab CI pipelines, no static Jenkins secret remains after migration.
- **SC-004**: In acceptance testing, 0 pull-request or merge-request runs obtain a token through a rule that does not explicitly name a pull-request event.
- **SC-005**: Disabling an account stops 100% of its tokens on the very next request; scope reductions and rule deletions take effect on the very next request.
- **SC-006**: 95% of exchanges complete in under 150 ms with warm provider keys.
- **SC-007**: 256 exchanges for the same account, rule and run within one minute all succeed and result in a single issued token.
- **SC-008**: A token issued for a 12-hour lifetime remains usable after a controller restart for its full lifetime.
- **SC-009**: Authenticating an API call with a service-account token performs no writes to the account's configuration, at a sustained 4,000 calls per minute.
- **SC-010**: A folder member can identify the reason for a failed exchange and re-test a fix without an administrator, in under 10 minutes, in usability testing with design-partner staff.
- **SC-011**: Every build started by a service account names the account and, for keyless access, the provider, repository, branch and run.
- **SC-012**: Support tickets tagged for bot accounts and token leaks fall by at least half within two quarters of design-partner rollout; median time to rotate a leaked bot credential falls from 6 days to under 1 hour (disable account or revoke token).

## Assumptions

- **Scope boundary**: Human users, the security realm, and human authorization are unchanged. No global permissions for service accounts. No interactive sign-in. Issuing identity tokens from Jenkins is out of scope.
- **Providers**: Only GitHub Actions and GitLab CI provider types in this release (Bitbucket Pipelines deferred).
- **Build authorization**: Builds started by a service account run under the controller's existing build-authorization configuration; a scope limits what the token may request, not what the resulting build may do at run time.
- **Mirror trust**: Rules applying to all providers by default can be matched by any same-named repository on any registered provider. Administrators are responsible for registering only issuers they trust; rule authors are shown the exposure and can restrict by provider. Public platforms (GitHub.com, GitLab.com) let anyone own a namespace not yet taken, so rules for repositories that exist on only one platform should be restricted to that provider.
- **GitLab merge-request branches**: GitLab does not supply a target branch, so Branch for merge-request runs is the source ref as given; rule authors should rely on the Event condition for merge-request runs.
- **Repository renames/transfers**: Trust is by name, not immutable repository id; renamed or transferred repositories must have their rules reviewed.
- **Usage view**: The account list shows "last used", not a usage graph.
- **Import helper**: Does not disable or alter the old bot user.
- **Lifetime caps**: Controller maximum default 12 hours (range 15 minutes–24 hours); static tokens at most 90 days; reuse threshold of 10 minutes is fixed.
- **Terminology**: "Service account" is the user-facing name.
- **Rollout**: Delivered in the first weekly release on or after 2 March 2027, enabled by default, aiming at the June 2027 long-term-support baseline.
- **Dependencies**: Controller has outbound access (directly or through proxy) to each registered provider's issuer; the controller's root URL is configured, since it is the required audience.
