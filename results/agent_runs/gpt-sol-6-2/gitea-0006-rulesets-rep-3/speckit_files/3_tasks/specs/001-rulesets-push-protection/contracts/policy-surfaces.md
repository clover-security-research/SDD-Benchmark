# Policy, Insights and Bypass Interfaces

## API v1

Paths are relative to `/api/v1`. `R` denotes `/repos/{owner}/{repo}` and `O` denotes `/orgs/{org}`. Use Gitea API authentication and token scopes alongside the permissions below. Lists take `page` and `limit` and return `X-Total-Count`.

| Operation | Method and path | Permission | Success |
| --- | --- | --- | --- |
| List policies | GET R/rulesets, O/rulesets | Repository reader or organization owner respectively | 200 |
| View policy | GET R/rulesets/{id}, O/rulesets/{id} | Same as list, with scope-checked ID | 200 |
| Create policy | POST R/rulesets, O/rulesets | Repository admin or organization owner | 201 |
| Edit policy | PATCH R/rulesets/{id}, O/rulesets/{id} | Admin of owning scope | 200 |
| Remove policy | DELETE R/rulesets/{id}, O/rulesets/{id} | Admin of owning scope | 204 |
| List evaluations | GET R/rule-insights, O/rule-insights | Repository reader or organization member, with per-repository read checks | 200 |
| View evaluation | GET R/rule-insights/{id} | Repository reader | 200 |
| List/view bypass requests | GET R/ruleset-bypass-requests[/{id}] | Repository reader | 200 |
| Submit reason | POST R/rule-insights/{id}/bypass-requests | Authenticated requester of an eligible block | 201, or 200 for an existing request |
| Decide request | POST R/ruleset-bypass-requests/{id}/decision | Eligible reviewer with repository read access | 200 |

- Policy fields are `name`, `enforcement` (`active`, `evaluate`, `disabled`), `target` (`branch` or `tag`), `conditions`, `rules`, `bypass_actors` and `reviewer_team_ids`. Selectors distinguish exact names, patterns, default branch and all refs. Rules carry a type and typed parameters. Bypass actors carry kind and stable identity within scope. Repository responses identify inherited rulesets and their owning organization. PATCH accepts optional mutable fields.
- Insights filters are `ruleset_id`, `actor_type` with `actor_id`, `outcome` and `branch`. Evaluation responses expose time, mode, source operation, actor, ref, old/new commit IDs, outcome and redacted rule details. Findings contain type, commit, path and line. Signature details distinguish author, committer and verified signer. Bypasses identify a configured actor or request. Organization results identify the visible repository.
- Submission accepts `reason`. Decisions accept `decision` (`approved` or `denied`) and optional `comment`. Responses include request scope, timestamps, status, sanitized text and decision metadata. Unauthorized callers receive the existing scope-appropriate 403/404 behavior, invalid payloads return 422, and decisions on expired or already decided requests return 409.
- Check and credential disclosure rules apply equally to paginated results, single records and error responses. Use the existing API Swagger conventions.

## Web and Git

Expose policy editors under organization and repository settings, external checks under repository settings, and reader-facing Insights for repositories and organizations. Repository readers can see inherited policy with source attribution and no edit action. Rule Insights has the API filters and links to redacted decision history. A blocked-push page shows metadata to repository readers and offers a separate authenticated reveal action for the requester and authorized reviewers. Apply CSRF checks to state changes, no-store to reveal responses, and exclude values from page bootstrap and request listings.

Git rejection text names the ruleset, rule, file and line where available and includes the blocked-push link. Receive-pack advertises push options. An eligible authenticated rejection with `git push -o 'ruleset.bypass-reason=reason'` submits one request for each eligible ref and ruleset, identifies the submitted requests in the response and leaves the push rejected. A later retry is a new attempt. Configured bypass actors and accepted delegated grants are reported in Insights. Delegated grants apply only to branch pushes within the full repository/ruleset/branch/requester scope.
