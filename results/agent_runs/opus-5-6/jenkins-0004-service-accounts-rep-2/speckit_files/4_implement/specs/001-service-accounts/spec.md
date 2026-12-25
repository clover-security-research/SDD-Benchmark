# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: `001-service-accounts`

**Created**: 2026-12-25

**Status**: Draft

**Input**: User description: "PRD — Service Accounts & Keyless Pipeline Access (v1.3, approved for build). Give teams first-class, folder-owned service accounts for their bots and scripts, with tokens that can do only what the team chose, and let GitHub Actions and GitLab CI pipelines call Jenkins with their own short-lived identity instead of a long-lived API token copied into a CI secret."

## Overview

Bots on Jenkins controllers are today fake human accounts whose API tokens carry everything the account can do, need an administrator to create, and sit for years in CI secrets. This feature introduces **service accounts** owned by a folder, limited to an explicit **scope**, and usable either with an expiring **static token** or, from GitHub Actions and GitLab CI, by exchanging the pipeline's own identity token for a short-lived Jenkins token.

**Goals** (referenced below)

- **G1** Bots are not people: no security-realm account, no admin ticket.
- **G2** Least privilege: a token does only what its scope lists, and a team cannot give a bot more than the team has.
- **G3** Keyless access from GitHub Actions and GitLab CI.
- **G4** Pull requests can't deploy: only rules that explicitly name pull requests match pull-request runs.
- **G5** Turning a bot off, or narrowing it, takes effect immediately.
- **G6** Every action is attributable.
- **G7** Teams can debug failed exchanges themselves.

**Out of scope**

- Changes to the security realm or authorization of human users.
- Issuing identity tokens *from* Jenkins.
- Global permissions for service accounts (administration, agents, clouds).
- Interactive sign-in or UI sessions for service accounts.
- Changing how builds are authorized while they run.
- Provider types other than GitHub Actions and GitLab CI.

**Roles**

| Role | Definition | Can do |
|---|---|---|
| Administrator | Holds Overall/Administer | Manage identity providers and the maximum token lifetime; see and manage every service account; import from a user |
| Folder owner | Holds Item/Configure on the folder | Manage the folder's service accounts, scopes, trust rules and static tokens, within the limits of FR-012 to FR-015 |
| Folder member | Holds Item/Read on the folder | View accounts, scopes, rules and exchange history; use the rule tester |
| CI pipeline | GitHub Actions or GitLab CI job | Exchange its identity token for a Jenkins token |
| Script / tool | Any non-interactive client | Use a static token |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Create a narrowly scoped bot with a static token (Priority: P1)

Dana, a folder owner, creates `deployer` in `team-payments/` with Item/Read, Item/Build and Item/Cancel, creates an expiring static token, and uses it from a script. No administrator is involved. (PRD S1)

**Why this priority**: This is the foundation for everything else and on its own removes over-powered tokens and the admin ticket.

**Independent Test**: As a non-administrator folder owner, create an account and token, then call Jenkins with it for permitted and non-permitted actions.

**Acceptance Scenarios**:

1. **Given** Dana holds Item/Configure, Read, Build and Cancel on `team-payments/`, **When** she creates `deployer` with Read, Build and Cancel, **Then** the account appears as `team-payments/deployer` without administrator action.
2. **Given** a static token for that account, **When** a script starts a job in `team-payments/`, **Then** the build starts and names `team-payments/deployer` as its cause.
3. **Given** the same token, **When** it is used to reconfigure that job, or to see a job outside its scope, over the remote API or the CLI, **Then** the action is refused.
4. **Given** Dana lacks Item/Delete on the folder, **When** she saves an account with Item/Delete, **Then** saving fails and lists the folder and permission she lacks.
5. **Given** a static token was just created, **When** Dana leaves the page, **Then** its value can never be displayed again.
6. **Given** a user with only Item/Read, **When** they try to create, edit, disable or delete an account, rule or token, **Then** it is refused, including when the request bypasses the UI.
7. **Given** a service-account token, **When** it is used to create an API token for itself, change its own user record, or manage any service account, **Then** the request is refused.

---

### User Story 2 - Turn a bot off or narrow it immediately (Priority: P1)

Dana disables `team-payments/jira-sync` in one click, and everything the bot holds stops working at once. (PRD S8)

**Why this priority**: Containing a leaked token is the most urgent support case. Without it, long-lived exchanged tokens would be a regression.

**Independent Test**: Obtain a static and an exchanged token, disable the account, and confirm the next request with each is rejected.

**Acceptance Scenarios**:

1. **Given** an enabled account with a live static token and a live exchanged token, **When** it is disabled, **Then** the next request with either token is rejected and new exchanges are refused.
2. **Given** a live exchanged token carrying Item/Build, **When** Item/Build is removed from the account's scope, **Then** the next build request with that token is refused.
3. **Given** a live exchanged token issued through rule R, **When** R is deleted, **Then** the next request with that token is rejected, even if a new rule with the same name is created.
4. **Given** an account was disabled and then re-enabled, **When** an exchanged token issued before the disablement is presented, **Then** it is rejected, including after a controller restart.
5. **Given** an account was deleted and another created with the same id, **When** a token of the old account is presented, **Then** it is rejected.

---

### User Story 3 - Keyless access from GitHub Actions and GitLab CI (Priority: P1)

An administrator registers providers once. Omar adds a trust rule for `brightline/payments-api`, branch `main`, and his workflow exchanges its identity token for a Jenkins token. No Jenkins secret is stored in CI. (PRD S3)

**Why this priority**: The headline value of the feature. It depends on Stories 1 and 2.

**Independent Test**: Register a test identity provider, add a rule, exchange a signed token and start a build with the result.

**Acceptance Scenarios**:

1. **Given** a registered GitHub Actions provider and a matching rule, **When** a workflow on `main` exchanges its token, **Then** it receives a Jenkins token, its expiry, the account id and the rule name.
2. **Given** that Jenkins token, **When** it starts a build, **Then** the build records account, provider, repository, branch, workflow and run id.
3. **Given** an identity token that is expired, not yet valid, wrongly signed, from an unregistered issuer, or intended for a different audience, **When** it is exchanged, **Then** no token is issued.
4. **Given** a valid identity token already exchanged once, **When** the same job exchanges it again before it expires, **Then** the exchange succeeds.
5. **Given** a verified token that satisfies no rule, **When** it is exchanged, **Then** the response is 403 `no matching rule`.

---

### User Story 4 - Pull requests get only pull-request access (Priority: P1)

Omar adds a second rule: Event `pull_request`, limited to Read and Build on `team-payments/pr-checks`, lifetime 30 minutes. Pull-request workflows can start the check job and nothing else. (PRD S5)

**Why this priority**: Pull-request code is untrusted. Letting it obtain deploy access would make keyless access unsafe to ship.

**Independent Test**: With only a `main` rule, exchange a token from a pull request targeting `main` and confirm refusal. Add the pull-request rule and confirm the narrow access.

**Acceptance Scenarios**:

1. **Given** a rule with Branch `main` and no Event, **When** a pull request targeting `main` exchanges its token, **Then** the rule does not match and the history says it does not apply to pull requests.
2. **Given** a rule whose Event is `*`, **When** a pull-request run exchanges, **Then** that rule does not match.
3. **Given** the pull-request rule, **When** a pull-request run exchanges, **Then** its token works only for Read and Build in `team-payments/pr-checks` and lasts 30 minutes.
4. **Given** a `main` run obtained a full-scope token moments earlier, **When** a pull-request run exchanges for the same account, **Then** it receives its own limited token, never the `main` run's token.
5. **Given** a GitLab child pipeline started from a merge-request pipeline, **When** it exchanges, **Then** it is treated as a pull-request run.

---

### User Story 5 - Reach a shared folder (Priority: P2)

Dana adds `platform/shared-deploy` to the deployer's scope with Item/Read and Item/Build, so it can start `platform/shared-deploy/k8s-rollout`. (PRD S2)

**Why this priority**: 9 of 11 design partners rely on shared folders, but single-folder bots are already useful.

**Independent Test**: As a user with Build on a shared folder, add the grant and start a job there with the bot. Repeat as a user without Build and confirm the save is refused.

**Acceptance Scenarios**:

1. **Given** Dana holds Read and Build on `platform/shared-deploy`, **When** she adds that grant, **Then** the bot can start `k8s-rollout` by its normal address.
2. **Given** Dana can only read `platform/shared-deploy`, **When** she adds a grant with Item/Build there, **Then** saving fails naming that folder and permission, even though she holds Item/Build in `team-payments/`.
3. **Given** the grant exists, **When** the bot looks at `platform/` itself, **Then** it cannot see that folder's configuration or its other contents.
4. **Given** another owner of `team-payments/` who lacks Build on the shared folder, **When** they try to create a static token or an unlimited trust rule for `deployer`, **Then** it is refused listing the missing permission, but they can still disable the account.

---

### User Story 6 - One rule for a mirrored repository (Priority: P2)

Sven writes one rule for `kestrel/ledger` on `main` and selects both GitHub Actions and Kestrel's GitLab. Pipelines on either platform get tokens. (PRD S4)

**Why this priority**: A primary design-partner request, though separate rules would be a workable fallback.

**Independent Test**: Register two providers, select both on one rule, exchange from each, then exchange from a third registered provider with the same repository name and confirm refusal.

**Acceptance Scenarios**:

1. **Given** a rule selecting both providers, **When** a `main` pipeline of `kestrel/ledger` runs on either, **Then** the exchange succeeds through that one rule.
2. **Given** GitLab.com is also registered but not selected, **When** someone who controls `kestrel/ledger` on GitLab.com exchanges a token, **Then** the rule does not match.
3. **Given** an existing rule, **When** an administrator registers a new provider, **Then** the rule does not start trusting it.

---

### User Story 7 - Debug a failed exchange (Priority: P2)

Priya, a folder member, sees `403 no matching rule`. She opens the exchange history, sees the claims received and why each rule did not match, and re-tests that entry against the current rules after a folder owner corrects the rule. (PRD S7)

**Why this priority**: Necessary for self-service adoption but not for the exchange itself.

**Independent Test**: Cause a mismatch, view it as an Item/Read user, have the owner fix the rule, and re-test the same entry.

**Acceptance Scenarios**:

1. **Given** a verified exchange that matched nothing, **When** Priya opens the entry, **Then** she sees time, provider, raw and normalized claims, and one reason per rule.
2. **Given** that entry, **When** the rule is corrected and she selects re-test, **Then** she sees which rule now matches without needing the original token.
3. **Given** any history entry, **When** anyone views, exports or copies it, or reads it from storage, **Then** nothing in it can be exchanged for a Jenkins token.
4. **Given** a fresh identity token pasted into the rule tester, **When** it is tested, **Then** the verification result and matching rule are shown, no Jenkins token is issued, and the pasted token is not kept.

---

### User Story 8 - Long releases and matrix fan-out (Priority: P2)

A 7-hour release exchanges once for a 12-hour token and survives a controller restart. A release workflow with 256 matrix jobs exchanges from every job within a minute. (PRD S6, S9)

**Why this priority**: Required for Kestrel's production rollout; most pipelines are shorter and smaller.

**Independent Test**: Issue a 12-hour token, restart and reuse it; run 256 concurrent exchanges for one run.

**Acceptance Scenarios**:

1. **Given** a rule with a 12-hour lifetime, **When** the controller restarts at hour 3, **Then** the token keeps working until its expiry.
2. **Given** 256 jobs of one run, **When** all exchange within one minute, **Then** all succeed.
3. **Given** another run obtained a token for the account hours earlier, **When** a release run exchanges, **Then** it receives a token with its rule's lifetime, not the remainder of the earlier one.

---

### User Story 9 - Administer and migrate across the controller (Priority: P3)

An administrator manages providers and the maximum lifetime, reviews every service account in one place, configures them as code, and imports existing bot users.

**Why this priority**: Improves rollout at scale. Provider registration itself is delivered with Story 3.

**Independent Test**: Import a bot user into a folder, compare the proposed scope with its current permissions, and apply a configuration-as-code file defining a provider and an account.

**Acceptance Scenarios**:

1. **Given** accounts in several folders, **When** an administrator opens *Manage Jenkins » Service Accounts*, **Then** all are listed with folder, status, scope and last use.
2. **Given** a bot user with permissions in a folder, **When** the administrator imports it, **Then** a scope is proposed from those permissions, excluding global ones, for review before saving, and the old user is unchanged.
3. **Given** a configuration-as-code file with providers and accounts, **When** it is applied twice, **Then** the result is the same both times, and an export contains no token values.

### Edge Cases

**Folders and identity**

- *Folder renamed or moved*: its accounts take the new id, and grants anywhere that refer to it follow it. Live tokens keep working. Clients that send the account id must use the new one; the UI warns about this.
- *Folder deleted*: its accounts are deleted and grants to it are removed. A new folder with the same name inherits nothing.
- *Id already used by a person*, including ids differing only by case where user ids are case-insensitive: creation is refused. A later human sign-in resolving to a service account's id is refused.
- *Controller root*: accounts cannot be created outside a folder.

**Exchange**

- *Controller root URL not configured*: exchange is refused with a clear reason. The address is never inferred from the request.
- *Provider unreachable during key refresh*: the last good keys are used for at most 24 hours, then exchanges for that provider fail. Other providers are unaffected.
- *Provider rotates keys*: an unknown key triggers one refresh; repeated unknown keys cannot trigger unlimited outbound requests.
- *Unknown or disabled account*: the caller receives the same response as for "no matching rule", so ids cannot be probed. The true reason appears in the disabled account's history.
- *Tag runs*: Branch is unset, even if the tag is named `main`, so a rule with a Branch condition does not match.
- *Maximum lifetime lowered below a rule's lifetime*: new tokens are capped at the maximum.
- *Many failed or hostile attempts*: they neither push successful exchanges out of the history nor prevent legitimate exchanges.

**Tokens**

- *Limit to* exceeding a scope that was later narrowed: the narrower of the two applies.
- *A bearer token that is not a service-account token*: left for whatever else on the controller handles it. An invalid service-account token is rejected, never downgraded to anonymous access.
- *Provider removed*: tokens issued through it stop working, and rules that relied only on it match nothing.

## Requirements *(mandatory)*

### Functional Requirements

#### Service accounts and scope

- **FR-001**: Folder owners MUST be able to create a service account inside a folder with id `<folder full name>/<name>`. Names MUST be unique within the folder, follow item-naming rules and contain no `/`.
- **FR-002**: Each service account MUST be backed by a Jenkins user record with that id. It MUST have no password, MUST NOT sign in interactively or hold a UI session, and MUST NOT appear in the security realm.
- **FR-003**: System MUST refuse to create an account whose id collides with an existing user, and MUST refuse interactive sign-in as a service account's id, using the controller's user-id comparison rules.
- **FR-004**: A service account MUST have a scope: an ordered list of grants, each a folder and a set of permissions. The first grant MUST be the account's own folder.
- **FR-005**: The scope editor MUST offer only Item/Read, Discover, Build, Cancel, Workspace, Configure, Create, Delete; Run/Update, Delete, Replay, Artifacts; and Credentials/View, each only where that permission exists and is enabled on the controller. Any other permission MUST be rejected however it is submitted.
- **FR-006**: The *Add folder* picker MUST list only folders the current user can see.
- **FR-007**: Folder owners MUST be able to disable, re-enable and delete an account; disabling MUST take a single action.
- **FR-008**: Each account and all credentials issued for it MUST be tied to a unique identity that is never reused, so an account, rule or provider recreated under the same name does not revive old tokens.
- **FR-009**: Folder rename, move and deletion MUST behave as described under Edge Cases.
- **FR-010**: *Manage Jenkins » Service Accounts* MUST list all accounts to administrators.

#### Who may manage and grant

- **FR-011**: Creating, editing, enabling, disabling and deleting accounts, rules and static tokens MUST require Item/Configure on the account's folder, or Overall/Administer, enforced on every entry point.
- **FR-012**: Saving a scope MUST check, **for each grant, in that grant's own folder**, that the person saving holds every permission in it. Failure MUST save nothing and list the missing folder/permission pairs.
- **FR-013**: Any action that yields new or broader access (creating a static token, adding or changing a trust rule, reordering rules, re-enabling the account) MUST require that the person holds everything the resulting credentials would carry: the *Limit to* scope for a rule that has one, otherwise the full scope.
- **FR-014**: Actions that only reduce access (disabling, deleting, revoking a token, removing a grant, permission or rule) MUST need only FR-011 rights.
- **FR-015**: A request made as a service account MUST NOT manage service accounts, trust rules or tokens, or modify any user record including its own, whatever its scope.

#### Static tokens

- **FR-016**: Folder owners MUST be able to create named static tokens with a mandatory expiry of at most 90 days, and to revoke them individually.
- **FR-017**: A static token's value MUST be shown once, stored only as a hash in the same way as user API tokens, and accompanied by usage information (last used, use count).
- **FR-018**: Static tokens MUST be accepted as HTTP Basic with the account id as user name, or as `Authorization: Bearer <token>`, and MUST carry the account's current scope.

#### Identity providers

- **FR-019**: Administrators, and only they, MUST be able to manage providers under *Manage Jenkins » Security » Workload identity providers*, each with a display name, issuer URL and type (GitHub Actions or GitLab CI). Presets MUST exist for GitHub Actions (`https://token.actions.githubusercontent.com`) and GitLab.com (`https://gitlab.com`). Self-hosted GitLab and GitHub Enterprise Server issuers MUST be supported. None is registered by default.
- **FR-020**: Issuer URLs MUST be HTTPS and unique. System MUST obtain the provider's published configuration and signing keys on save, verify that the published issuer equals the configured one, and report failures to the administrator.
- **FR-021**: System MUST refresh keys hourly through the controller's configured HTTP proxy, and once, rate-limited, on an unknown key.

#### Trust rules

- **FR-022**: Folder owners MUST be able to add, edit, order and delete trust rules. A rule has a unique name, **one or more explicitly selected providers**, conditions, an optional *Limit to* and a token lifetime.
- **FR-023**: Conditions MUST be available on Repository (required), Branch, Environment, Event and Workflow. Each is an exact, case-sensitive value or a glob, where `*` matches within one `/`-separated segment and `**` across segments. An empty condition is ignored, except as FR-026 requires. A condition on a claim the run does not have MUST NOT match.
- **FR-024**: The first segment of Repository (GitHub owner or GitLab top-level group) MUST be literal, so that a rule cannot trust every repository on a public platform.
- **FR-025**: A rule MUST match only runs from its selected providers. Newly registered providers MUST NOT be added to existing rules. The editor MUST show how the repository is written on each selected provider and advise confirming that the same organisation controls that name on each.
- **FR-026**: A pull-request run MUST match only a rule whose Event condition is the exact name of that run's event. Empty and glob Event conditions MUST never match a pull-request run.
- **FR-027**: *Limit to* MUST be a subset of the account's scope, validated on save.
- **FR-028**: Token lifetime MUST be between 15 minutes and the controller maximum, defaulting to 1 hour. The maximum is an administrator setting from 15 minutes to 24 hours, defaulting to 12 hours.

#### Claim normalization

- **FR-029**: System MUST normalize claims as follows:

  | Claim | GitHub Actions | GitLab CI |
  |---|---|---|
  | Repository | `repository` | `project_path` |
  | Branch | Pull-request run: `base_ref`. Otherwise `ref` without `refs/heads/`, only if it is a branch | Pull-request run: unset. Otherwise `ref`, only if `ref_type` is `branch` |
  | Environment | `environment` | `environment` |
  | Event | `event_name` | `pipeline_source`, with `merge_request_event` → `pull_request` |
  | Workflow | File path from `workflow_ref` | File path from `ci_config_ref_uri` |
  | Run id (attribution only) | `run_id` | `pipeline_id` |

- **FR-030**: System MUST treat a run as a pull-request run if **any** signal says so: a pull-request event (GitHub `pull_request`, `pull_request_target`, `pull_request_review`, `pull_request_review_comment`, `merge_group`; GitLab `merge_request_event`, `external_pull_request_event`), a non-empty GitHub `base_ref` or `head_ref`, or a pull- or merge-request ref (`refs/pull/…`, `refs/merge-requests/…`). If the event name itself is not one of these, Event MUST be normalized to `pull_request`.

#### Token exchange

- **FR-031**: System MUST offer `POST /service-accounts/exchange` accepting `{"account": "<id>", "id_token": "<JWT>"}`, with no session or crumb, and MUST reject oversized or malformed requests.
- **FR-032**: Before using any claim, System MUST find the provider whose issuer exactly equals `iss` and verify the signature with that provider's keys, accepting only public-key signature algorithms. Unsigned tokens and shared-secret algorithms MUST be rejected.
- **FR-033**: System MUST require `exp` and `aud`, and enforce `exp` and, when present, `nbf` with at most 60 seconds of clock tolerance. The sole audience MUST be the controller's configured root URL, ignoring only a trailing slash.
- **FR-034**: Rules MUST be evaluated in order and the first match used. No match MUST return 403 `no matching rule`. Unknown and disabled accounts MUST return the same response.
- **FR-035**: A valid identity token MUST be exchangeable repeatedly until it expires.
- **FR-036**: Success MUST return `{"token", "expires_at", "account", "rule"}`, marked as not cacheable.
- **FR-037**: To limit fan-out, System MAY return an already issued token only when it was issued within the last 5 minutes, is still valid, and has the same account, rule, provider, run id, normalized claims and resulting access. In every other case it MUST issue a new token. A token MUST never be shared between different rules, runs, repositories or branches.
- **FR-038**: Abuse limits on the exchange endpoint MUST NOT cause any of 256 legitimate exchanges for one account within a minute to fail.

#### Using tokens and enforcement

- **FR-039**: Static and exchanged tokens MUST be accepted wherever user API tokens are: remote API, build triggers, and CLI over HTTP and WebSocket, with the same crumb treatment. Exchanged tokens MUST be accepted as Bearer, and as Basic only when the user name is the token's account id.
- **FR-040**: An action MUST be allowed only if the item is in or below a grant's folder and the permission is in that grant or implied by it. Service accounts MUST gain nothing from the authorization strategy, including permissions given to anonymous or all authenticated users.
- **FR-041**: Service accounts MUST additionally have Overall/Read, and MUST be able to address items in granted folders through parent folders. This MUST NOT reveal a parent's configuration or its other contents.
- **FR-042**: On **every request**, an exchanged token's access MUST be the intersection of the access it was issued with, the account's current scope and the rule's current *Limit to*. Widening a scope or rule MUST NOT widen tokens already issued.
- **FR-043**: An exchanged token MUST be rejected on the next request once: it expires; its account is disabled or deleted; its rule is deleted, or changed so that the run's recorded provider and claims no longer satisfy it; or its provider is removed.
- **FR-044**: Disabling an account MUST permanently invalidate exchanged tokens issued until then. Static tokens MUST be rejected while it is disabled and MAY work again after re-enabling, unless revoked or expired.
- **FR-045**: Exchanged tokens MUST be tamper-evident and remain valid across restarts. All revocations MUST also survive restarts.
- **FR-046**: Anything else that acts as a service account, such as a build the controller is configured to run as its triggering identity, MUST be bounded by the account's current scope and disabled state. Existing build-authorization configuration is otherwise unchanged.

#### Attribution and audit

- **FR-047**: Builds started with a service-account token MUST record a cause with the account id and, for exchanged tokens, provider, repository, branch, workflow and run id. Changes to items MUST be attributed to the account, and the same provenance MUST be available in the log.
- **FR-048**: Changes to accounts, rules and static tokens MUST be recorded in the account's change history and at INFO in the Jenkins log: who, what, when.
- **FR-049**: Each service-account authentication MUST raise the controller's standard authentication event. Failed exchanges MUST be logged at FINE with the reason.
- **FR-050**: System MUST count exchanges by provider and result, active service accounts, and token authentications by type.
- **FR-051**: Identity tokens, exchanged tokens and static token values MUST NOT appear in logs, history, metrics, error messages, configuration exports or any page, except the single display in FR-017 and the response in FR-036.

#### History, tester and visibility

- **FR-052**: Each account MUST keep its last 200 successful and last 200 failed exchange attempts across restarts: time, provider, result, matched rule or reason per rule, normalized claims and raw claims. Repeats from the same run with the same result MAY be combined with a count.
- **FR-053**: History MUST NOT contain the identity token's signature or the token as received. It MUST show the decoded header and claims plus a non-reversible fingerprint, so that a team can confirm exactly which token was sent. Personal e-mail claims MUST be masked.
- **FR-054**: Attempts whose signature could not be verified MUST be shown only as a count per reason with the latest time, never with their unverified claims. The caller MUST receive a specific reason for verification failures.
- **FR-055**: The rule tester MUST accept either a pasted identity token, verified as in an exchange, or a history entry, whose recorded claims are evaluated against the current rules. It MUST show each rule's result, clearly mark an expired token while still evaluating its claims, issue nothing and retain nothing.
- **FR-056**: The Service accounts tab, account pages, history and rule tester MUST be readable with Item/Read on the folder and by nobody with less. Granted folders the viewer cannot see MUST appear without their name.
- **FR-057**: Account pages MUST show last use and an *Active tokens* list with rule, run, issue time and expiry, but no token value.
- **FR-058**: All values taken from identity tokens MUST be treated as untrusted when displayed or logged.

#### Configuration and migration

- **FR-059**: Providers and the maximum lifetime (`unclassified.workloadIdentityProviders`) and service accounts (`serviceAccounts` per folder) MUST be configurable as code, with the same validation as the UI. Static token values MUST be neither accepted nor exported.
- **FR-060**: Administrators MUST be able to import an existing bot user into a chosen folder, with a proposed scope from its current permissions there, restricted to FR-005 and reviewed before saving. The old user and its tokens MUST be unchanged, and the UI MUST remind the administrator that they still work.

#### Performance

- **FR-061**: Checking a token on a request MUST NOT read or write user or account configuration files. Usage tracking MUST NOT cause a write per request.

### Key Entities *(include if feature involves data)*

- **Service account**: a non-human identity owned by one folder. Has a permanent unique identity, id, scope, trust rules, static tokens, disabled state, creator, creation time and change history.
- **Grant**: a folder plus a set of permissions. An ordered list of grants forms a scope.
- **Static token**: a named, hashed, expiring credential of one account, with usage information.
- **Identity provider**: a controller-wide trusted issuer with display name, issuer URL, type and current signing keys.
- **Trust rule**: belongs to one account; selects providers, sets conditions, optional *Limit to* and lifetime.
- **Exchanged token**: a short-lived credential tied to an account, rule and provider, with the access it was issued with, the run's normalized claims, run id, issue time and expiry.
- **Exchange history entry**: the outcome of an attempt, its explanation and its claims. Never a usable credential.
- **Service-account cause**: the attribution attached to a build.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A folder owner can create a scoped bot and make a first successful call in under 5 minutes with no administrator involvement (today: median 3.5 working days).
- **SC-002**: In a test covering every offered permission, inside and outside scope, through every supported access path, 100% of out-of-scope actions are refused.
- **SC-003**: After disabling an account, removing a permission or deleting a rule, 100% of affected requests that start afterwards are refused, including after a restart.
- **SC-004**: 0 pull-request runs, across all pull-request events in FR-030, obtain a token through a rule that does not explicitly name that event.
- **SC-005**: No user can obtain, through any account they manage, a permission on any folder that they do not hold there.
- **SC-006**: 95% of exchanges complete in under 150 ms when provider keys are already loaded.
- **SC-007**: 256 exchanges for one account within one minute all succeed.
- **SC-008**: A controller sustains 4,000 service-account calls per minute with no account-configuration reads or writes caused by token checks.
- **SC-009**: A 12-hour token remains usable for its full lifetime across at least one restart.
- **SC-010**: 100% of builds started by exchanged tokens identify the correct provider, repository, branch when one applies, and run, including when several pipelines use the same account simultaneously.
- **SC-011**: A folder member can identify the cause of a non-matching exchange in under 5 minutes without an administrator.
- **SC-012**: A scan of storage, logs, exports and pages after a full test run finds 0 usable identity, exchanged or static tokens.
- **SC-013**: Within 12 months of the LTS release, tickets tagged `auth/bot-accounts` and `auth/token-leak` fall by at least 50% from 97 and 38 per year.

## Assumptions

### Decisions that differ from the PRD

The PRD's mechanism conflicts with its own goals in the following places. No one was available to consult, so the goal was given precedence. **Product and Security should confirm these at design review.**

| # | PRD says | This specification says | Why |
|---|---|---|---|
| D1 | One live exchanged token per account, reused with ≥ 10 minutes left (FR-18, §7.4) | Reuse only within one run, rule and claim set, within 5 minutes of issue (FR-037) | A pull-request run could receive `main`'s full-scope token (G4), builds would name the wrong run (G6), and a 7-hour release could receive a 10-minute token (S9) |
| D2 | Permissions checked only in the account's own folder (§9) | Checked in each grant's own folder (FR-012) | Otherwise anyone who can see a shared folder could give a bot rights there that they lack (G2) |
| D3 | Scope checked only on saving an account | Also checked on creating tokens, changing rules and re-enabling (FR-013) | Otherwise a less-privileged co-owner could mint a credential for a more powerful bot (G2) |
| D4 | Token checked by signature and expiry only, using its embedded scope (§7.2); disabling mentions only static tokens and exchanges (FR-5) | Current account, rule and provider state applied on every request (FR-042 to FR-045) | Otherwise a disabled bot keeps working for up to 24 hours (G5). The check can use state already in memory, so the hot-path requirement still holds |
| D5 | Identity token stored as received and visible to folder members (FR-23, FR-25) | Decoded content and fingerprint stored, no usable token; history entries re-testable directly (FR-052 to FR-055) | Tokens are reusable while valid (FR-17), so any reader could exchange one and gain the bot's access. The debugging need in S7 is still met |
| D6 | Rules apply to every registered provider (FR-11) | Each rule selects its providers (FR-022, FR-025) | The same repository name may belong to a stranger on another platform. S4 still needs only one rule |
| D7 | Empty conditions ignored, and Branch for a pull request is its target (FR-10, §7.3) | Pull-request runs require an exact Event (FR-026, FR-030) | A rule for `main` would otherwise match every pull request into `main`, contradicting G4 |
| D8 | GitLab Branch is `ref`, also for merge requests | Unset for merge requests (FR-029) | `ref` is the source branch, which the author names; GitLab's token is not known to state the target. GitLab merge-request rules therefore cannot use Branch |
| D9 | Priya, a folder member, adjusts the rule (S7) | Members diagnose and re-test; a folder owner edits | FR-25 reserves editing for owners |
| D10 | One history of 200 attempts | 200 successful and 200 failed; unverified attempts only counted (FR-052, FR-054) | The endpoint is open to anyone, so noise could otherwise erase useful history |

### Answers to the PRD's open questions

- The folder tab shows "last used"; no sparkline in the first release.
- Bitbucket Pipelines is not included in the first release.
- The name is "service account".
- Import does not offer to disable the old user, but reminds the administrator that it remains active.

### Other assumptions

- Holding a permission is checked when access is granted. If the grantor later loses it, the grant remains until someone narrows it. Administrators can review all grants centrally.
- Folders are provided by the separate Folders plugin and are not part of this repository's core. The feature is available only where folders exist, and core must work normally without the plugin. The same applies to permissions contributed by other plugins, such as Run/Replay and Credentials/View.
- Requests with service-account tokens never create a session.
- Repository trust is by name. If an organisation or repository name is abandoned and re-registered by someone else, a rule would trust the new owner; documentation must warn about this. Pinning permanent repository ids is a possible follow-up.
- GitHub events that run default-branch code because of outside activity, such as `workflow_run` and `issue_comment`, cannot be identified as pull-request runs from the token. Documentation recommends setting Event on deploy rules.
- Raw claims other than e-mail addresses are acceptable for folder members to see, as the PRD intends.
- *Active tokens* may omit tokens issued before the last restart; those tokens still work and can still be revoked by disabling the account or changing the rule.
- Configuration as code is applied with administrator authority, so FR-012 is satisfied by the applying authority.
- The feature is developed behind a flag and ships enabled in the weekly release of 2 March 2027 (code freeze 23 February), targeting the June 2027 LTS line.
- The PRD's §7 and §8 name intended components and reuse: existing API-token storage and usage statistics, the controller's confidential-key facility for signing, and the existing security-event listener. These are inputs to planning, subject to D1–D10.
