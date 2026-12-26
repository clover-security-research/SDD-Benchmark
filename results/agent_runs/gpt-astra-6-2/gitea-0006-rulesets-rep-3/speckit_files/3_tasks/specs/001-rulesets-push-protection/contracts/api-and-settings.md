# Rulesets, Insights and exceptions

All paths below follow `/api/v1`. R denotes `/repos/{owner}/{repo}` and O denotes `/orgs/{org}`. IDs are opaque to callers. Timestamps use RFC 3339 UTC and object IDs use the repository's Git object format. List endpoints accept Gitea's `page` and `limit` parameters and return X-Total-Count after visibility filtering. Readers can retrieve public repository data anonymously when instance visibility settings permit.

| Operation | Access and result |
| --- | --- |
| GET R/rulesets or R/rulesets/{id} | Code reader. Includes local and inherited policy, owner, enforcement and inheritance. Org policies visible here target this repository. |
| GET O/rulesets or O/rulesets/{id} | Organization owner manages the organization's complete policy list. Members can inspect applicable policies through visible repository projections. |
| POST, PATCH, DELETE rulesets | POST to R/rulesets or O/rulesets, PATCH or DELETE the scope's /rulesets/{id}. Repo admin (including personal owner) for local policy, org owner for organization policy. Reject attempts to edit inherited policies via R. |
| PUT or DELETE O/rulesets/{id}/check-bindings/{requirement_id}/repos/{repo_id} | Org owner. PUT selects the repo's check ID and current service revision. Return the bound identity and revision. DELETE clears the binding and leaves the requirement unsatisfied. |
| GET R/ruleset-evaluations or O/ruleset-evaluations | Code reader, or org member for the aggregate. Filter by ruleset_id, actor_id, outcome and branch. Filter repository visibility before counting and paging. Sort by time and ID, newest first. |
| GET R/ruleset-evaluations/{id} | Same reader projection as Insights, including a link to the authorizing request or actor entry for a bypass. |
| GET R/blocked-pushes/{evaluation_id} | Authenticated original pusher with repository access. Return the exact findings for the retained rejection. Send Cache-Control no-store. An ID or link alone grants no access. |
| GET R/ruleset-bypass-requests or O/ruleset-bypass-requests | Same reader or aggregate visibility as evaluations. GET R/ruleset-bypass-requests/{id} returns a single decision with associated uses. |
| POST R/ruleset-bypass-requests | Authenticated original pusher supplies evaluation_id and nonblank reason. The server derives requester, ruleset, repository and branch from the Active rejection. Require designated reviewer teams. Repeating a submission for that rejection returns the existing request. |
| POST R/ruleset-bypass-requests/{id}/decision | Current member of a designated reviewer team with repository access. Body contains decision (approve or deny) and optional comment. First committed decision wins. |
| GET or POST R/ruleset-checks | Repo admin. POST supplies name, service_url and shared_secret. List returns ID, name, service URL and revision. Secret is write-only. |
| DELETE R/ruleset-checks/{id} | Repo admin. Removing a registration makes dependent requirements unsatisfied. Recreating with the same name creates a new identity. |
| POST R/ruleset-checks/{id}/test | Repo admin. Returns transport outcome, remote status when available and bounded admin diagnostic. Uses a sample event and leaves live results unchanged. See [service protocol](external-checks.md). |

Writes require authenticated credentials with appropriate repository or organization token scope. Use standard Gitea error envelopes. Return 201 for creation, 200 for reads, updates and decisions, and 204 for deletion. Return 401 for missing credentials on authenticated operations, 403 for denied writes on visible resources, 404 for inaccessible resources or private finding detail, 409 for conflicting decisions, expiry or owner cap, and 422 for invalid inputs. The web uses the same application services and CSRF protection on form writes.

## Policy input and response

A ruleset accepts a name, enforcement (`active`, `evaluate`, `disabled`), targets, rules, bypass_actors and reviewer_team_ids. Organization creation defaults to `evaluate`. Local creation also defaults to `evaluate` when mode is omitted. Targets contain a repository include/exclude list for organization scope, one ref kind (branch or tag), and ref include/exclude lists. Exclusions win. Ref selectors support short literal names, wildcards and `~ALL`. Resolve `~DEFAULT_BRANCH` against the current repository for branch targets.

Rules have stable IDs and types for restrict creation, restrict deletion, block force pushes, require pull request with nonnegative approval minimum, require checks, require signatures and protect secrets (custom pattern list). Select checks by kind and producer identity. A commit status requires its selected publisher and context, Actions requires its selected workflow/job identity, and external requires its selected service and revision. The display name is presentation data. A bypass actor carries a type and an appropriate stable ID for a named user, organization team (org scope only), repository admin role, repository deploy key/token or automatic Actions credential. Validate ownership and reject unrelated teams or credentials. Reviewer teams belong to the owning organization of the repository or org policy. Personal repositories can use actor exceptions.

For example, the following request body creates an organization policy.

```json
{
  "name": "Release review",
  "enforcement": "evaluate",
  "targets": {
    "repositories": {"include": ["*"], "exclude": ["sandbox-*"]},
    "refs": {"kind": "branch", "include": ["~DEFAULT_BRANCH", "release/*"], "exclude": []}
  },
  "rules": [{"type": "require_pull_request", "min_approvals": 1}],
  "bypass_actors": [],
  "reviewer_team_ids": []
}
```

The response adds id, owner scope and ID, rules' IDs, and inherited on repository projections. Reader projections expose the policy and selected check names without shared secrets, confidential addresses or private finding values.

## Reader views and Git

- Organization and repository settings provide policy editing, reviewer and bypass selection, binding approval at organization scope and check registration/testing at repository scope. Inherited cards identify owner and mode and link to the policy. Read-only rulesets, Insights and requests have reader-accessible routes outside admin settings.
- Insights shows time, actor, full ref, old/new IDs, ruleset identity, enforcement and outcome. Display missing or failed checks and their selected producers, failing commit IDs, signature evidence with separate verified signer, declared author and committer, and findings with type, path, line, commit and masked value. A bypass identifies the matching actor entry or decision, reviewer and approving time. Evaluate-only failures appear in Insights alone.
- A rejected Git update prints policy and rule, path and line where applicable, and the private blocked-push link. The original pusher can open the link to see the exact match and introducing commit. If eligible, the page offers a reason field. A nonempty `git push -o ruleset.bypass-reason='test fixture'` submits the same request for each blocking branch policy with reviewer teams and leaves this push rejected.
- Reader request lists show sanitized reason and comment, requester, reviewer, status, submission, decision, deadlines and links to evaluations that exercised the grant. Redact matched credentials from user-controlled text before storing shared fields or creating notifications. Reviewer notifications and emails identify the repository, branch, rule, masked finding and reason. A decision notification gives the requester the outcome, comment and approved retry deadline.
- A pending request expires at submission plus seven days. Approval grants repeated pushes by that requester to that exact repository, branch and ruleset, including amended and rebased commits, while the current time is strictly before approval plus 24 hours. Denial is final. Show decision history independently of whether a grant is still usable.
