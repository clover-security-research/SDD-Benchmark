# Research: Organization Rulesets & Push Protection

## Decisions

### Evaluate every matching policy as a shared service

**Decision**: Add a shared `services/ruleset` evaluator. It loads organization rulesets targeting the repository, repository-owned rulesets, and all matching ref rules. Every Active requirement composes with existing protected-branch/tag policy; no policy can cancel another. Evaluate rulesets record failures while allowing the update, and Disabled rulesets are omitted.

**Rationale**: Gitea’s receive and pull-request code currently asks for a single matching protected branch through `models/git/protected_branch_list.go`. The specification requires multiple inherited rulesets and legacy protection to intersect. GitHub documents cumulative applicable rulesets and branch protection, while GitLab describes group rules working alongside project protections. Keeping all behavior in a service also gives web and API paths the same authorization and outcomes.

**Alternatives considered**: Convert organization rulesets into copied repository protection rows; rejected because repository administrators could alter inherited copies and changes would be difficult to propagate. Choose one highest-priority policy; rejected because a less restrictive policy could mask another applicable requirement.

Sources: [GitHub rulesets](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/about-rulesets), [GitLab repository protection](https://docs.gitlab.com/user/project/repository/protect/).

### Store owner-scoped configuration and explicit evaluation records

**Decision**: Use typed XORM models in `models/ruleset`. Store ruleset selectors, rules, bypass actors, and reviewer team IDs in typed JSON-backed configuration. Persist evaluations separately with indexed owner/repository, ruleset, actor, ref, time, outcome, old/new SHA, and rule-detail fields. Persist bypass requests and external-check configuration/results in their own rows.

**Rationale**: Existing branch protection stores its typed settings in JSON in `models/git/protected_branch.go`, while audit events and commit statuses are independently queried. Separate evaluation rows support filters and retention without rewriting ruleset config. Append a model migration and register new models as required by Gitea.

**Alternatives considered**: One polymorphic table for configuration, evaluations, requests, and checks; rejected because their lifecycles and query patterns differ. One table per policy option; rejected because it adds joins and migration surface without a need to query individual rules outside their owner ruleset.

### Enforce at receive, merge, and status boundaries

**Decision**: Call the shared evaluator from `routers/private/hook_pre_receive.go` for branch and tag updates, and from pull-request merge/readiness and signature paths in `services/pull`. Union the required commit-status contexts from every matching ruleset with existing protection contexts. Keep push-protection scanning in pre-receive so findings reject the update before ref movement.

**Rationale**: Gitea already routes HTTP and SSH pushes through the private pre-receive handler. Pull-request protection checks and required status aggregation are centralized in `services/pull/check.go`, `services/pull/merge.go`, and `services/pull/commit_status.go`; they currently use one matching branch rule. GitLab’s documented secret push protection also runs in pre-receive and scans pushed changes rather than unchanged history.

**Alternatives considered**: Enforce only in settings/API handlers; rejected because Git pushes and merge endpoints bypass those handlers. Rewrite legacy branch-protection storage; rejected because existing protected-branch behavior must remain compatible and additive.

Sources: [GitLab secret push protection](https://docs.gitlab.com/user/application_security/secret_detection/secret_push_protection/), [GitLab push rules](https://docs.gitlab.com/user/project/repository/push_rules/).

### Scan only added lines and retain bounded finding detail

**Decision**: Derive newly introduced content from old/new commit graph diffs using the existing Git repository and receive environment. Scan added lines with a curated set of 40 built-in patterns and ruleset custom patterns; skip binary blobs and files over 1 MB. Store finding metadata with the evaluation, encrypt matched text with Gitea’s existing secret helper, and apply insight retention. Show exact matched text to the blocked pusher and designated reviewers; redact that value for general Rule Insights readers.

**Rationale**: This follows FR-010 and FR-011 while keeping the readable audit record useful without exposing a credential candidate to every reader of a public repository. `modules/secret` provides encryption using the instance secret key. GitHub’s push-protection documentation similarly describes a blocked-push detail flow and scanning limits; Gitea’s bounds remain those in the specification.

**Alternatives considered**: Store and display cleartext matches to all insight readers; rejected because a detected value can be a usable credential and repository insights are readable by anonymous visitors for public repositories. Store only a hash; rejected because the blocked-push page must show the matched text to the pusher and reviewer.

Sources: [GitHub push protection](https://docs.github.com/en/code-security/concepts/secret-security/push-protection), [GitHub detection scope](https://docs.github.com/en/code-security/reference/secret-security/secret-scanning-scope).

**Custom pattern choice**: Represent each custom detector as a named Go regular expression and validate it with Go’s RE2-based `regexp` package when a ruleset is saved. This keeps the detector format small and avoids introducing a regex engine dependency. GitHub and GitLab both document regex-based custom secret patterns, though their engines and limits are product-specific.

Source: [GitHub custom patterns](https://docs.github.com/en/code-security/reference/secret-security/custom-patterns), [GitLab custom detection rules](https://docs.gitlab.com/solutions/components/secret_detection/).

### Represent delegated bypass as a single-decision state machine

**Decision**: Persist each request with requester, ruleset, repository, branch, reason, status, created/expiry timestamps, and one decision actor/time. Decide using a conditional pending-to-approved/denied update so the first decision wins. Pending requests expire after seven days; approval grants the requester access to bypass only that ruleset on that branch for 24 hours, including rebased/amended retries. Record the request and any used bypass in insights and audit logging.

**Rationale**: This directly implements FR-013 through FR-015 and makes concurrent decisions safe with a compare-and-set database update. GitHub uses designated reviewers and seven-day request expiry; the 24-hour scoped authorization is the feature’s explicit Gitea rule.

**Alternatives considered**: Treat approval as a one-time commit-SHA exception; rejected because the specification explicitly allows rebasing and amending. Allow later reviewers to replace a decision; rejected by the first-decision requirement.

Sources: [GitHub bypass requests](https://docs.github.com/en/enterprise-cloud%40latest/code-security/concepts/secret-security/bypass-requests), [GitHub managing requests](https://docs.github.com/en/code-security/how-tos/secure-your-secrets/manage-bypass-requests/manage-bypass-requests).

### Run external checks as bounded background work

**Decision**: Create a pending check status for the target head SHA, enqueue the configured outbound request, and update the result to success or failure on completion. Bind each result to its exact head SHA and do not allow an old response to satisfy a newer head. Invoke the service through Gitea’s outbound-request policy and a request HMAC using the encrypted shared secret. Enforce the configured timeout and byte limits; a timeout, non-success HTTP status, or invalid response becomes failure.

**Rationale**: External service timeouts must not hold a Git receive request open. Existing commit-status records can represent named check states, and required-check evaluation already consumes commit statuses. GitLab documents asynchronous external checks and rejects responses associated with stale heads. The repository has shared outbound host policy in `modules/setting/security.go`, an HTTP client policy for webhooks, and encrypted-secret helpers.

**Alternatives considered**: Call all checks synchronously during pre-receive; rejected because external service latency would directly delay pushes and cannot produce a useful pending status. Accept results for any SHA on the branch; rejected because a stale response could incorrectly authorize a different commit.

Sources: [GitLab external status checks](https://docs.gitlab.com/user/project/merge_requests/status_checks/), [GitLab status checks API](https://docs.gitlab.com/api/status_checks/).

### Reuse Gitea settings, audit, notifications, API, and retention patterns

**Decision**: Add feature settings in `modules/setting` and document them in `custom/conf/app.example.ini`; use existing audit `Record` APIs, notification and mail services, API DTOs under `modules/structs`, and Swagger generation. Prune expired evaluations through a scheduled task, analogous to audit-event retention.

**Rationale**: This keeps instance controls and management consistent with current Gitea behavior. The repository’s configuration guide requires updating the example configuration and the external configuration cheat sheet when implementing settings.

**Alternatives considered**: Add a standalone worker or notification framework; rejected because Gitea already has queues, cron tasks, audit services, and notification/mail paths.

## Prior Art Summary

GitHub’s rulesets establish cumulative policy evaluation, explicit enforcement modes, typed bypass actors, and reviewer-mediated secret-push exceptions. GitLab separates protected refs, push rules, approvals, and external status checks while allowing group protections to compose with project policy. These patterns inform the architecture only where they do not conflict with the supplied specification; Gitea-specific defaults, actor support, scan limits, and bypass duration come from the spec.
