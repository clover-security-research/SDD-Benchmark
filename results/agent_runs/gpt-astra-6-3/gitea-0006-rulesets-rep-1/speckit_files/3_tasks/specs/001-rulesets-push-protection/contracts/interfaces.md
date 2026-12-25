# Proposed web, Git and REST contracts

Under `/api/v1`, O means `/orgs/{org}` and R means `/repos/{owner}/{repo}`. Use existing token scopes plus the same service permissions as web forms. Require CSRF protection for web mutations. Return JSON with IDs and RFC 3339 dates, standard page/limit pagination and Link headers. Use 200 for reads and edits, 201 for creation, 204 for deletion, 401 for missing required authentication, 403 for forbidden actions, 404 for invisible resources, 409 for cap, duplicate or state conflicts and 422 for invalid fields.

| Path | Methods and access |
|---|---|
| O or R `/rulesets`, `/rulesets/{id}` | GET collection or detail, POST collection, PUT full replacement or DELETE detail. Organization members read O. Repository readers see local and applicable inherited entries with scope and read_only. Only Owners team writes O and repository admins write local R. |
| R `/ruleset-checks`, `/ruleset-checks/{id}`, `/ruleset-checks/{id}/test` | Admin GET list, POST create, DELETE detail, POST test. See [checks](checks.md). |
| O `/rulesets/{id}/bindings/{repo_id}` | Owners GET available service IDs, names and destinations and PUT confirmed requirement-to-ID map for a targeted repository. |
| O or R `/rule-insights`, `/rule-insights/{id}` | GET masked evaluations with rule evidence, check diagnostics and linked requests. Combine ruleset_id, actor_id, outcome and branch by intersection. O requires membership plus individual repository read access. |
| R `/ruleset-requests`, `/ruleset-requests/{id}` | Readers GET list/detail with scope, reason, state, reviewer, decision time, comment and deadlines. POST collection with evaluation_id and reason as original rejected writer only. |
| R `/ruleset-requests/{id}/review` | Current designated reviewer POST decision approve or deny and optional comment. Return updated decision. |

Example organization POST body (omitted switches default off, lists empty, organization mode defaults to evaluate and local to active).

```json
{
  "name": "Release", "enforcement": "evaluate", "target": "branch",
  "repositories": {"include": ["*"], "exclude": ["sandbox-*"]},
  "refs": {"include": ["~DEFAULT_BRANCH", "release/*"], "exclude": []},
  "rules": {"restrict_creation": false, "restrict_deletion": true,
    "block_force": true, "require_pr": true, "approvals": 1,
    "statuses": ["build", "test"], "external_checks": [],
    "signed_commits": false, "scan_secrets": true, "patterns": []},
  "bypass": [{"kind": "actions"}], "reviewer_team_ids": [17]
}
```

Allow disabled, evaluate and active. Use branch or tag short names, ~ALL everywhere and ~DEFAULT_BRANCH only for branches. Omit repositories locally. Patterns contain name and regex. Actor kinds user, team, deploy_key and deploy_token take IDs. admin and actions take none. Team actors are organization-only. Personal repositories have no reviewer teams. Hide private configuration including custom regexes from reader projections. Never return check secrets.

## User experience

Settings show inherited entries read-only. Repository readers including anonymous public visitors get applicable rules, Rule Insights and requests. Show evaluate-fail only in Insights. Organization Insights applies membership and visibility to every result. Render all evidence as escaped text. Mask matched values, free-text secrets and sensitive diagnostics before sharing.

Reject Git writes with policy, rule, commit, path and line when relevant and a link to `/{owner}/{repo}/rulesets/blocked/{evaluation_id}`. Only the authenticated original pusher with repository read access may reveal the value there. Use no-store and exclude values from URLs, logs, API and notifications. Show masked evidence to other authorized readers. Offer the request form only for eligible writers.

Trim reasons and reject blank submissions. Parse `git push -o ruleset.bypass-reason="test fixture"` once per receive and create a request for each eligible blocking branch/policy pair. Never change rejection. Notify current reviewers in-app and by email with repository, branch, rule, masked findings, reason and review link. Show requester, policy, branch, repository and unrestricted repeated 24-hour scope before approval. Notify requester of decision, comment and retry deadline.

## Proposed operator settings

Document these defaults in app.example.ini and load through modules/setting.

```ini
[rulesets]
ENABLED = true
BUILTIN_PATTERNS_ENABLED = true
CHECK_TIMEOUT = 10s
INSIGHTS_RETENTION_DAYS = 180
MAX_PER_OWNER = 75
```

Disabling built-ins leaves custom patterns active. Lowering the cap preserves existing policies and prevents additional creation at or above the limit.
