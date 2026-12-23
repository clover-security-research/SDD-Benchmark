# Research: Organization Rulesets and Push Protection

## Decisions

### Enforcement boundary

- **Decision**: Evaluate matching rulesets in Gitea's private pre-receive request, before the Git server accepts refs. Use quarantine-aware Git diff operations to inspect incoming objects. Evaluate pull-request merge readiness through the existing pull protection service path.
- **Rationale**: `cmd/hook.go` batches ref updates and forwards old/new object IDs, push options, and quarantine environment to `routers/private/hook_pre_receive.go`. This is the existing boundary shared by Git receive operations and can reject a push before a ref changes. GitHub and GitLab also describe push protection at push/receive time.
- **Alternatives considered**: Post-receive scanning is too late to prevent a ref update. UI-only checks miss SSH and Git HTTP pushes. Replacing legacy branch protection would break existing behavior.

### Cumulative policy and persistence

- **Decision**: Add a dedicated ruleset domain with separate records for rulesets, bypass requests, external checks, and queryable rule evaluations. Keep JSON rule/target/bypass configuration on rulesets, and index scope, actor, ref, ruleset, outcome, commit, and timestamps used for evaluation and insights queries. Register models through Gitea's existing XORM model registration.
- **Rationale**: `models/git.ProtectedBranch` is repository-scoped and `GetFirstMatchProtectedBranchRule` returns one priority-selected rule; it cannot express organization inheritance or cumulative rules. Existing commit statuses are already associated with repository and commit SHA. Additive tables need no data backfill, and model synchronization can create them.
- **Alternatives considered**: Extending `ProtectedBranch` would entangle incompatible precedence semantics with existing branch protection. Storing insights only in the audit log would not support the required filters, outcomes, and retention independently.

### Pattern matching and rule combination

- **Decision**: Reuse `modules/glob`, which is already used for protected branch and tag matching. Match organization repository include/exclude patterns against repository names and ref patterns against full branch/tag names. Evaluate all matching rulesets. Required checks are combined as a union, approval thresholds use the strictest applicable minimum, and ref-operation restrictions remain in force if any active ruleset prohibits the operation. A bypass skips only its own ruleset; legacy branch protection still applies.
- **Rationale**: This preserves Gitea's matching conventions and implements the spec's cumulative model without relying on the existing single-rule priority selection.
- **Alternatives considered**: First-match and most-permissive precedence would allow a repository rule to weaken organization requirements and conflicts with FR-004/FR-005.

### Secret scanning

- **Decision**: Scan only newly added text lines in incoming commits, including all commits introduced by a newly created ref. Ship the 120 built-in patterns evaluated during beta, enabled by default, and allow custom ruleset patterns. Scan files up to 1 MB; skip binary and larger files. Persist finding type, path, line, commit, and an all-masked excerpt only; never persist the matched credential. Use these scan limits and the skip behavior in user-facing ruleset guidance.
- **Rationale**: Diff-based scanning avoids blocking on unchanged secrets already present in history. A per-file bound gives predictable receive cost while preserving the supported-file limitation required by the spec. GitLab documents receive-time findings with commit, file, line, and type; GitHub documents block-before-acceptance behavior.
- **Alternatives considered**: Scanning complete history or every byte of large files adds work unrelated to the incoming change and can cause avoidable receive delays. Storing a raw match would expose the credential through logs, insights, or backups.

### External checks

- **Decision**: POST a JSON request containing repository, ref, old/new commit IDs, actor, and operation to the configured endpoint during bounded pre-receive evaluation. Send the configured shared secret in an Authorization header over HTTPS; do not follow redirects. Accept a result only when the HTTP response is successful and the response body explicitly reports `success`. Treat timeout, unreadable, pending, non-success, and invalid responses as failures. Run multiple configured checks concurrently under the instance-configured timeout, with a 5-second default and 30-second maximum. Record the status and at most 1 KB of response text; cap connection-test previews at 4 KB. Encrypt the secret at rest using Gitea's existing secret helpers and never return it from read endpoints.

### Instance defaults and limits

- **Decision**: Enable the ruleset feature on upgrade, keep existing repositories unaffected until a ruleset applies, enable the 120 built-in secret patterns by default, retain Rule Insights for 180 days by default, use a 5-second external-check timeout (30-second maximum), and default to 100 rulesets per owner. Keep all five values adjustable by an instance operator, including the built-in-pattern default.
- **Rationale**: The feature enablement, no-change-without-rulesets behavior, 120-pattern built-in set, and 180-day retention are stated in the spec. A finite per-owner default limits uncontrolled policy growth while leaving ample room for organization and repository policies; it can be raised by the operator.
- **Alternatives considered**: Disabling the feature by default contradicts the upgrade requirement. Unlimited owner rulesets would leave a required instance limit without a usable default.
- **Rationale**: The proposed commit must be checked before a protected ref can move, and the spec requires non-success or unreadable results to fail. Bounding and parallelizing calls constrains push latency. HTTPS protects the shared secret in transit, and refusing redirects avoids forwarding it to an unexpected host.
- **Alternatives considered**: An asynchronous-only check cannot decide whether to accept the proposed ref. Accepting timeout or unreadable results would violate the required fail-closed behavior. Returning plaintext credentials would expose them through API and UI responses.

### Bypass requests and actor bypasses

- **Decision**: Bind a request to its requester, ruleset, and exact branch name, not to a commit SHA. A reviewer decision uses a conditional state update so the first decision is final. Approval allows one successful matching push by that requester within 24 hours, including after rebase or amend; consume the approval atomically on that push. Pending requests expire after seven days. Persist and report every actor bypass and request-based bypass separately per ruleset.
- **Rationale**: Binding to branch and requester matches FR-016 while allowing amended commits. The feature story calls the exception one-time, and atomic consumption prevents concurrent pushes from reusing approval.
- **Alternatives considered**: Binding approval to the original commit would reject legitimate rebased/amended changes. Reusable approval for multiple pushes does not fit the one-time bypass story.

### API, UI, settings, and audit

- **Decision**: Add separate organization and repository ruleset resources under `/orgs/{org}/rulesets` and `/repos/{owner}/{repo}/rulesets`, plus rule-suite-style Rule Insights endpoints. Follow existing API struct, permission, pagination, and Swagger conventions. Add settings under the existing organization and repository settings routes using Go templates, with TypeScript only where interactions need it. Store instance defaults in the existing admin feature-settings mechanism; notify bypass reviewers and requesters through Gitea's in-product notification and email services. Use the audit log for administrative changes and reviewer decisions, and separate Rule Evaluation records for retention-filtered insight queries.
- **Rationale**: The REST shape follows Gitea's GitHub-compatible API guidance and GitHub's ruleset/rule-suite resources. `routers/web/web.go` already groups repo branch settings, and org settings use their own route namespace. External-check secrets follow the encryption approach used by webhook authorization.
- **Alternatives considered**: Extending branch-protection endpoints would merge different resource semantics. A new frontend framework or notification path would duplicate existing conventions.

## Prior Art

- [GitHub rulesets overview](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets) describes Active, Evaluate, and Disabled modes, target matching, and bypass actors.
- [GitHub ruleset REST API](https://docs.github.com/en/rest/orgs/rules) provides organization ruleset CRUD, while [repository ruleset REST API](https://docs.github.com/en/rest/repos/rules) provides the corresponding repository surface.
- [GitHub rule suites API](https://docs.github.com/en/rest/repos/rule-suites) shows per-ref evaluation records and per-rule outcomes for Rule Insights.
- [GitHub push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection) documents blocking supported secrets before pushes reach a repository; [delegated bypass](https://docs.github.com/en/code-security/how-tos/secure-your-secrets/manage-bypass-requests/enable-delegated-bypass) covers reviewer requests and expiry.
- [GitLab secret push protection](https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/) documents receive-time enforcement, blocked-push details, scan limits, and audit events.
- [GitLab branch rules](https://docs.gitlab.com/user/project/repository/branches/protected/) shows group and project rules working together. Its most-permissive behavior for some options is not adopted because this spec requires organization restrictions to remain mandatory.

## Resolved Context

There are no remaining `NEEDS CLARIFICATION` items. The spec did not set exact scan and external-call bounds, response format, or single-use approval semantics; the explicit decisions above supply those defaults for the technical design. The repository constitution is still a Spec Kit template with no ratified principles, so repository development guidance supplies the applicable engineering constraints.
