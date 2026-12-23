# Research: Organization Rulesets and Push Protection

## Receive and merge enforcement

**Decision**: Evaluate rulesets for each ref in Gitea's private pre-receive handler. Reject a receive before refs move when any matching Active ruleset fails. Persist a failed evaluation before returning the rejection; record accepted pass, bypass, and Evaluate outcomes after the ref update in post-receive. Run the same policy checks for UI/API merges through the receive path, and expose earlier merge readiness through `services/pull`. Preserve existing protected-branch and protected-tag checks as independent requirements.

**Rationale**: `cmd/hook.go` delegates receive hooks into `routers/private/hook_pre_receive.go`, which has the old/new object IDs, ref, actor, pull request context, quarantine object directories, and push options. `preReceiveBranch` already checks deletion, force pushes, signatures, protected files, and merge readiness. `routers/private/hook_post_receive.go` runs after the refs move and is suitable for accepted outcomes and asynchronous check scheduling; rejected pushes never reach post-receive, so their failures must be saved in pre-receive. Existing protected branches select one prioritized matching rule; rulesets must instead aggregate all organization and repository rules that match. See [backend guidelines](../../docs/guidelines-backend.md).

**Alternatives considered**: Replace `ProtectedBranch` with a generalized ruleset model; rejected because this release explicitly keeps current branch protection and adds a separate organization-level policy layer. Run external HTTP checks synchronously in pre-receive; rejected because timeouts and retries would block pushes on remote service availability.

## Target composition and enforcement modes

**Decision**: Store organization and repository rulesets separately from legacy branch protection. Match organization repository include/exclude patterns first, then match branch or tag include/exclude patterns. Resolve `~DEFAULT_BRANCH` against the repository's current default branch and `~ALL` against any ref of the selected kind. Use `modules/glob` for persisted glob patterns and validate patterns when saved. Every matching active rule applies; a repository ruleset or its bypass cannot weaken an organization ruleset. Disabled rulesets are skipped. Evaluate rulesets produce would-pass/would-fail Insight results without affecting the update.

**Rationale**: This follows FR-003 to FR-005 and the repository's existing glob implementation in `modules/glob` and protected branch matching in `models/git/protected_branch.go`. GitHub documents organization rulesets, include/exclude targeting, Evaluate mode, and Rule Insights. GitLab confirms group and project protections can both apply, but generally combines settings using the most permissive result; that behavior conflicts with this feature's explicit all-rules-must-pass requirement.

**Alternatives considered**: Copy GitLab's permissive group/project combination; rejected because it would allow repository settings to weaken the specified organization floor. Copy GitHub's exact `fnmatch` semantics; use Gitea's glob syntax instead to keep matching consistent with the current codebase, while documenting the selectors and validating patterns.

**Prior art**: [GitHub organization rulesets and Rule Insights](https://docs.github.com/en/enterprise-cloud%40latest/organizations/managing-organization-settings/managing-rulesets-for-repositories-in-your-organization), [GitHub ruleset targeting and available rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets), [GitLab group and project protection composition](https://docs.gitlab.com/user/project/repository/branches/protection_rules/).

## Ref updates, commit checks, and secret scanning

**Decision**: Keep ref mutation validation in pre-receive and call a dedicated ruleset evaluator that returns per-rule results for every matching ruleset. Require pull requests, review counts, named commit statuses, external status checks, and verified signatures in the pull-request merge readiness path and final merge receive validation. Identify signature validity by registered GPG/SSH signing key, independent of commit email. For secret scanning, enumerate commits newly introduced by the update, inspect added diff lines only, and skip binary files and files larger than 1 MB. A new branch uses the repository's unreachable-commit range so existing shared history is not rescanned.

**Rationale**: Current enforcement lives in `routers/private/hook_pre_receive.go`; merge checks are in `services/pull/check.go` and `services/pull/merge.go`. Signature parsing exists in `routers/private/hook_verification.go` and `services/asymkey`; the feature's email-independent key requirement needs an explicit key-identity verification path. The pre-receive hook receives quarantine paths and can inspect incoming Git objects before ref updates. GitLab's documented secret push protection also uses server-side receive checks and reports commit, file, line, and secret type.

**Security decision**: Interpret the spec's “matched text” as a masked matched excerpt in persisted findings, Insight pages, rejection output, and notifications. Keep the raw candidate in memory only during scanning and never log it. This lets users identify the finding while preventing public repository readers from retrieving a full credential through Rule Insights, which FR-020 makes visible to repository readers. File, line, commit, and secret type remain visible as required.

**Alternatives considered**: Scan full repository history or entire file contents; rejected because the spec explicitly limits scanning to new commits and added lines, and bounds file size. Persist and display the raw matched credential; rejected because it would store and republish a credential that the rejected push did not move into the repository.

**Prior art**: [GitLab secret push protection](https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/), [GitHub available rules](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets).

## Bypass actors and requests

**Decision**: Represent bypass permission per ruleset and ref update. Resolve users, teams, repository Admin, deploy credentials, and Gitea Actions to an explicit actor identity. A request is tied to requester, ruleset, repository, and full ref; approval remains valid for 24 hours independent of commit IDs, while an undecided request expires after seven days. Store the decision with an atomic first-writer-wins transition. A bypass of one ruleset does not bypass any other applicable ruleset. Accept request reasons through the web flow or the Git push option `gitea.ruleset-bypass-request=<reason>`; cap the UTF-8 reason at 4 KB. A request submitted with a rejected push is persisted, but the ref remains blocked until approval.

**Rationale**: `modules/private/pushoptions.go` and `HookOptions` already pass key/value Git push options into Gitea's receive path. GitHub documents designated reviewers, request notifications, seven-day undecided expiry, and Rule Insights for bypass activity. The spec defines the additional requester/ref binding and 24-hour approved window.

**Alternatives considered**: Bind approval to commit hashes; rejected because amended and rebased commits are explicitly covered. Let an approval skip all rulesets; rejected because FR-015 and the edge cases require independent ruleset decisions.

**Prior art**: [GitHub delegated bypass and requests](https://docs.github.com/en/enterprise-cloud%40latest/organizations/managing-organization-settings/managing-rulesets-for-repositories-in-your-organization), [GitHub bypass request concepts](https://docs.github.com/en/enterprise-cloud%40latest/code-security/concepts/secret-security/bypass-requests).

## External checks and outbound network access

**Decision**: Persist repository external-check configuration with its shared secret encrypted. On each targeted push or pull-request head update, create a pending run and enqueue an outbound request; attach the result to the relevant commit as `ruleset/<name>`. Required checks gate pull-request merge while pending or failed. Use an HMAC-SHA-256 signature over the exact request body, a default 10-second timeout, up to three retries after the initial attempt with backoff, a maximum of five redirects, a 4-KB test response preview, and a 1-KB result detail preview. Any HTTP non-success response, timeout, or unreadable result is recorded as failed.

Use Gitea's outbound egress policy and proxy selection for check calls, including explicit operator configuration for private/internal service addresses. Revalidate every redirect target through that policy. Do not call the external service synchronously from pre-receive; the current Git ref is accepted or rejected by local rules, then check status is updated asynchronously and can block a later merge.

**Rationale**: Gitea provides outbound filtering and dial-time address validation in `modules/egress`; local targets require explicit IP allow entries under the current policy. This supports the spec's internal-service requirement without bypassing the instance's configured egress controls. Existing commit status infrastructure is in `models/git/commit_status.go` and `services/pull/commit_status.go`. GitLab's external status checks use shared-secret HMAC authentication and a status tied to a specific source-head SHA.

**Alternatives considered**: Store the shared secret as plaintext; rejected because Gitea encrypts other stored credentials with `modules/secret`. Follow redirects without destination checks; rejected because it would bypass the outbound policy. Fail an incoming push because an asynchronous remote check is pending; rejected because the spec gates merge on the check and the worker cannot know its result synchronously.

**Prior art**: [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/), [GitLab status-check API](https://docs.gitlab.com/api/status_checks/), [Gitea outbound egress policy](../../modules/egress/policies.go).

## Rule Insights, audit, metrics, and settings

**Decision**: Keep audit events and Rule Insights as distinct data. Audit ruleset CRUD, external-check configuration changes, and bypass request decisions through `services/audit`. Store each ref/ruleset evaluation and per-rule result in queryable tables with repository, ruleset, actor, ref, outcome, and time indexes. Record bypass-request changes and bypass uses in the same Insight history. Prune Insights after the configured retention period, defaulting to 180 days. Publish aggregate outcomes, secret-type block counts, bypass decision timing, and external-check latency/failure metrics with bounded labels. Add typed operator options in a dedicated settings section and update `custom/conf/app.example.ini`.

**Rationale**: Existing audit records are intended for administrative changes, while the new history is needed to filter individual evaluations. `services/audit` already handles audit records; `modules/metrics` is the integration point for aggregate counters and histograms. `docs/development.md` requires new settings to be added both to typed settings and `app.example.ini`.

**Alternatives considered**: Use audit events as the only Insight store; rejected because FR-019 to FR-021 require queryable per-ref and per-rule outcomes, while the existing audit trail is for administrative actions. Use actor, ref, repository, or matched content as metric labels; rejected because these labels have unbounded cardinality and may expose sensitive values.

## Project constitution and unresolved scope

The checked-in `.specify/memory/constitution.md` is an unfilled template; no project principles can be derived from it. Repository-specific constraints were taken from `docs/guidelines-backend.md`, `docs/guidelines-frontend.md`, `docs/testing.md`, `docs/development.md`, and `docs/guidelines-refactoring.md`.

The spec does not define a public REST API, so this plan adds none. The user-facing web interface and Git push option cover the required operations. Any later API proposal should follow `docs/guidelines-backend.md` and Gitea's Swagger conventions.
