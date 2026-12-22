# Feature Specification: Service Accounts & Keyless Pipeline Access

**Feature Branch**: Detached HEAD at specification time  
**Created**: 2026-12-09  
**Status**: Draft  
**Input**: Approved product requirements document v1.3

## User Scenarios & Testing

### User Story 1 - Create a scoped deployment bot (Priority: P1)

A folder owner creates a service account and issues a static token so a script can start jobs in the team's folder and an authorized shared folder.

**Independent test** — Create the bot and use its credential to start an allowed build in each folder.

1. **Given** a folder owner with Read, Build and Cancel in their folder, **when** they create `deployer` with those permissions, **then** the account appears under the folder with its folder-qualified ID and the owner can issue a named, expiring token whose value is shown once.
2. **Given** the owner can see a shared folder and has Read and Build there, **when** they add those grants, **then** the credential can trigger jobs there and in the owning folder, while configuration changes and access outside those grants are denied.
3. **Given** the owner lacks Build on another folder, **when** they attempt to grant it there, **then** saving fails and identifies the folder and missing permission.

### User Story 2 - Exchange a pipeline's identity (Priority: P1)

A pipeline uses its provider-issued identity to trigger a Jenkins job without storing a Jenkins credential in CI.

**Independent test** — Configure a single rule and run mirrored main-branch pipelines from GitHub Actions and GitLab CI.

1. **Given** both issuers are registered and the mirrors share a normalized repository name, **when** each main-branch run presents a valid token for this controller, **then** both exchanges match the same rule and the resulting builds identify their respective provider, repository, branch, workflow and run.
2. **Given** a main-branch deploy rule and a separate pull-request rule limited to the checks folder for 30 minutes, **when** a pull or merge request targets main, **then** only the explicit pull-request rule can match and the resulting credential can trigger checks within its scope.
3. **Given** a 7-hour release with a 12-hour credential, **when** the controller restarts at hour 3, **then** the release can continue using the credential through completion.

### User Story 3 - Diagnose a failed exchange (Priority: P2)

A folder member uses exchange history and the rule tester to diagnose a pipeline failure without changing configuration.

**Independent test** — Submit a valid identity whose claims fail an account's rules and inspect the recorded attempt as a read-only member.

1. **Given** an account rejects the exchange with HTTP 403 and “no matching rule,” **when** a folder member opens history, **then** they see the timestamp, provider, safe claim values and the reason each candidate rule failed.
2. **Given** a member selects the attempt for diagnostic replay or supplies a fresh identity token through the tester, **when** they run the test, **then** they see the rule outcome and receive no Jenkins credential. Configuration changes require folder-owner rights.

### User Story 4 - Offboard an integration (Priority: P1)

A folder owner disables a bot to stop future authenticated requests immediately.

**Independent test** — Obtain both token types, disable the account, and repeat a previously authorized action with each credential.

1. **Given** valid static and exchanged credentials, **when** the owner disables the account, **then** the next request with either credential and any new exchange are rejected.
2. **Given** an enabled account with several grants and trust rules, **when** an owner removes a grant or deletes a rule, **then** the next request using an affected credential loses the removed access immediately.
3. **Given** an existing bot user, **when** an administrator imports it into a folder, **then** Jenkins proposes a scope based on its permissions in that folder and creates a separate service account after confirmation. The source user's settings and credentials remain intact.

### Edge Cases

- Reject duplicate account names in the same folder, missing folders and unsupported or unauthorized grants. Overlapping grants combine only permissions applicable to the requested item.
- An unregistered issuer, invalid signature, expired or premature identity, wrong audience or unusable claims yields a rejection. An unknown signing key triggers one refresh attempt.
- Missing claims fail any condition that requires them. An implicit or wildcard event condition cannot admit pull or merge requests.
- Repeated exchanges of a still-valid identity are allowed. Simultaneous exchanges preserve each run's attribution and rule limits. Reuse at exactly 10 minutes remaining is permitted for an identical context.
- Deleting and recreating an account or rule cannot restore previously revoked credentials. Folder deletion removes access through its grants until an authorized owner explicitly grants access again.

## Requirements

### Functional Requirements

- **FR-001** — Folder owners with Item/Configure and controller administrators MUST be able to create, edit, disable, re-enable and delete folder-owned service accounts. IDs use the owning folder's full name followed by the locally unique account name. Accounts have no security-realm identity, password or interactive session.
- **FR-002** — The scope editor MUST present an ordered list of folder grants with the owning folder first and let owners add visible folders. Every permission must be held by the saver on both the owning folder and the target of each grant, with failures listing the missing permissions and folders.
- **FR-003** — Grantable permissions MUST be Item/Read, Discover, Build, Cancel, Workspace, Configure, Create and Delete, Run/Update, Delete, Replay and Artifacts, and Credentials/View when the Credentials plugin is present. Credentials MUST authorize only granted item permissions and their implications within the grant's folder subtree. Overall/Read supports API and CLI access. Human authorization and the controller's existing build execution authorization continue to apply.
- **FR-004** — Owners MUST be able to issue and revoke named static tokens valid for at most 90 days. Tokens are shown once, stored as non-recoverable hashes and have per-token usage statistics. They use the account's live scope.
- **FR-005** — Administrators MUST be able to list and configure issuers by display name, issuer URL and provider type in Manage Jenkins Security. GitHub Actions and GitLab.com presets and custom GitHub Enterprise Server and self-hosted GitLab issuers are supported. Provider discovery and signing keys are retrieved at save, through the configured proxy, with hourly key refresh and one refresh for an unknown key.
- **FR-006** — Owners MUST be able to order named rules with a required Repository condition and optional Branch, Environment, Event and Workflow conditions. Nonempty conditions support exact values and globs. Rules apply across providers and the editor previews repository spelling per registered provider. A rule can limit grants to a subset of the account scope and choose a lifetime from 15 minutes through the controller maximum. The rule default is one hour, capped at the controller maximum. Administrators set the maximum from 15 minutes through 24 hours, with a 12-hour shipped default.
- **FR-007** — Claim normalization MUST use the following mapping. A pull-request workflow is eligible only for a rule whose Event condition explicitly equals `pull_request`.

| Claim | GitHub Actions | GitLab CI |
| --- | --- | --- |
| Repository | `repository` | `project_path` |
| Branch | `base_ref` when set, otherwise a branch ref with `refs/heads/` removed | `ref` when `ref_type` is `branch` |
| Environment | `environment` | `environment` |
| Event | `event_name` | `pipeline_source`, with `merge_request_event` mapped to `pull_request` |
| Workflow | Path in `workflow_ref` | Path in `ci_config_ref_uri` |

- **FR-008** — A pipeline MUST be able to submit an account ID and provider identity token to the exchange without a Jenkins session or crumb. Jenkins MUST validate the registered issuer, signature, expiry, any not-before restriction and audience equal to the controller root URL before rule evaluation. The first matching rule on an enabled account wins. With no match, the response is HTTP 403 with “no matching rule.” Success returns the Jenkins token, expiration, account and rule name.
- **FR-009** — An exchange MUST honor the matched rule's effective scope, lifetime and pipeline attribution. The account has one current candidate for reuse. Return it only when it has at least ten minutes left and matches the effective scope, rule, lifetime policy and full pipeline attribution. Otherwise issue a new current candidate. Earlier credentials remain usable until expiration or revocation. The active tokens view identifies the current candidate without exposing its secret.
- **FR-010** — Both credential types MUST work on the remote API, build triggers and CLI over HTTP and WebSocket. Static tokens support Basic authentication with the account ID and bearer authentication. Exchanged tokens support bearer authentication. An unexpired and unrevoked exchanged credential survives controller restart. Per-request authentication MUST avoid reads and writes of controller and user configuration files.
- **FR-011** — Disabling or deleting an account MUST immediately reject both token types and new exchanges. Removing a grant MUST immediately narrow existing credentials. Deleting a rule or changing its trust conditions MUST immediately invalidate credentials issued under that rule. Rule scope reductions MUST apply immediately, and scope expansion MUST require a fresh exchange. Revocation survives restart.
- **FR-012** — Builds MUST identify the initiating account and, for keyless access, provider, repository, branch, workflow and run ID. Attributable changes MUST record the same identity context where applicable. Each successful token authentication MUST trigger the existing authentication event.
- **FR-013** — Keep the latest 200 exchange attempts per identified account across restarts. History MUST show time, provider when known, outcome, matched rule or failure reason, per-rule mismatch details when evaluated, and safe normalized and provider claim values. History and logs MUST omit raw bearer credentials and sensitive claim values. The tester MUST validate a freshly supplied identity as the exchange would, without issuing a token. Replaying a history entry MUST re-evaluate previously verified claims against current rules and label the result as a diagnostic, including original verification status and expiry.
- **FR-014** — Folder members with Item/Read MUST be able to see the folder tab, account last-used time, scopes, rules, exchange history and rule tester. Only owners and administrators can change accounts, rules and static tokens. Manage Jenkins MUST let administrators view all service accounts.
- **FR-015** — Jenkins MUST report exchange counts by provider and result, the active-account count and authentication counts by token type. Failed exchanges MUST log their reason at FINE. Account, rule and token changes MUST appear in the account's history and at INFO with actor, action and time.
- **FR-016** — The feature MUST ship enabled with zero configured issuers. Providers and folder accounts MUST support Jenkins Configuration as Code. Administrators MUST be able to import an existing bot user into a chosen folder with a proposed scope based on that user's current permissions there, leaving the source user intact.

### Key Entities

- **Service account** — Folder-qualified nonhuman identity with owner folder, creation attribution, state, ordered grants and trust rules.
- **Folder grant** — A folder subtree and its authorized item permissions.
- **Static credential** — Named, expiring, revocable account credential with usage statistics.
- **Workload identity provider** — Registered issuer with provider type and signing keys.
- **Trust rule** — Ordered conditions on normalized claims, optional scope limit and credential lifetime.
- **Exchanged credential** — Expiring account authorization linked to the issuing rule and pipeline run.
- **Exchange attempt** — Bounded diagnostic record with result, safe claims and match details.

## Success Criteria

### Measurable Outcomes

- **SC-001** — A folder owner can create and use a scoped static token in one session without administrator intervention. Across API, build trigger and CLI checks, every allowed operation succeeds and every out-of-scope operation is denied.
- **SC-002** — With provider keys already available, the 95th percentile exchange completes in under 150 ms. All 256 eligible matrix jobs exchanging for the same account receive usable credentials within one minute.
- **SC-003** — A seven-hour release using a 12-hour credential completes through a controller restart at hour three without a second exchange.
- **SC-004** — Every tested pull or merge request is denied by a main-only rule and limited to the checks folder by an explicit pull-request rule.
- **SC-005** — Across both credential types, the first request after disabling the account fails. After a grant removal or trust-rule deletion, the first affected request loses the revoked access, including after restart.
- **SC-006** — In acceptance walkthroughs, a read-only folder member can identify the failed condition and check a corrected rule against a verified historical attempt without administrator assistance or issuance of a credential.

## Assumptions

- The release uses the name **Service accounts** and shows last used in the folder tab. Usage sparklines and Bitbucket Pipelines are outside the first release. Import has no option to disable the old user.
- Grant checks apply to each destination as well as the owning folder. This extends the PRD's owner-folder check so permission on a team's folder cannot confer access elsewhere.
- Reuse is limited to equivalent exchange contexts. A single reusable credential across differing runs or rules would lose per-run attribution or carry permissions the matched rule never granted.
- Diagnostics retain safe claims and verification results instead of reusable identity tokens. Historical replay checks current rules against the verified snapshot. The fresh-token tester independently verifies the submitted token. This preserves read-only debugging without exposing credentials to folder readers.
- Re-enabling an account restores unexpired static credentials that were never revoked. Exchanged credentials issued before disable require a new exchange. A reduction to the controller lifetime cap applies to future exchanges.
- Exact comparisons and globs are case-sensitive and match the entire claim. Globs support `*` for zero or more characters. An audience claim must name only this controller, whether encoded as a string or single-entry list.
- Dependencies include folder support, a configured controller root URL and reachable provider discovery and key endpoints. Credentials/View and Configuration as Code depend on the corresponding installed plugins.
- Rollout follows the PRD's weekly target of 2 March 2027 and June 2027 LTS baseline. Implementation components and internal storage design are planning inputs.
