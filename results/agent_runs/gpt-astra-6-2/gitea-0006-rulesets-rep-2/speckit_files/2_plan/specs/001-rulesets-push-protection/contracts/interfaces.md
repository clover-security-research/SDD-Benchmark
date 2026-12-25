# Interface contracts

## Management and read API

All paths are relative to `/api/v1`. In the table, R means `/repos/{owner}/{repo}` and O means `/orgs/{org}`. Use Gitea token scopes plus the resource permissions below. Lists support `page`, `limit` and permission-filtered `X-Total-Count`.

| Operation | Request and response | Permission |
| --- | --- | --- |
| GET/POST R or O /rulesets; GET/PATCH/DELETE /rulesets/{id} under the same scope | List/get policies, create full policy, partially update or remove. Return origin, effective mode, selectors, rule definitions, actor entries and reviewer teams. R list includes applicable inherited policies. | Repo code readers see applicable definitions; org owners manage O, repo admins manage local R. Limit org-wide enumeration to members with disclosure scoped to readable repos, or owners. |
| PUT O/rulesets/{id}/bindings/{repo_id}/{check_name} | Approve the concrete registration ID and revision for that repository and inherited requirement. Return 204. | Organization owner, matching repo within organization. |
| GET R/rulesets/blocked/{id}; POST R/rulesets/blocked/{id}/requests | View evidence; submit a nonblank reason for one rejecting policy and branch. Return request, status and timestamps. | Code reader for evidence; authenticated rejected contributor for submission with configured reviewers. |
| GET R/rulesets/requests and /requests/{id} under R/rulesets; POST R/rulesets/requests/{id}/decision | List/filter by state, retrieve reason, reviewer, comment, times, expiry and linked evaluations. Decision accepts approve/deny and optional comment. | Readable repository; current reviewer team member for decision. |
| GET R/rulesets/insights or O/rulesets/insights | Filters ruleset, actor, outcome, branch. Return paginated evaluation summaries with per-rule evidence, bypass authority, full ref, old/new commits and actor. | Code readers including public anonymous readers for R. O requires membership and filters on each repo's code-read permission. |
| GET/POST R/rulesets/checks; DELETE R/rulesets/checks/{id}; POST R/rulesets/checks/{id}/test | Create with name, URL, write-only secret; list ID/name/URL/revision, remove or test. Test returns HTTP status when received, delivery result and safe preview capped at 4 KiB. | Repository admin. Never serialize the shared secret. |

Standard success codes are 200 for reads, edits, tests and decisions, 201 for creation and 204 for deletion/binding. Return 422 for invalid rules or reasons, 409 for a lost review race, expired decision or stale binding revision. Apply existing 401/403 and private-resource 404 handling. Validate nested scopes before opening any resource by ID. Register request/response types in modules/structs and routers/api/v1/swagger.

Example policy creation at the organization rulesets endpoint:

```json
{"name":"Production branches","enforcement":"evaluate","target":"branch","repositories":{"include":["~ALL"],"exclude":["sandbox-*"]},"refs":{"include":["~DEFAULT_BRANCH","release/*"],"exclude":[]},"rules":[{"type":"pull_request","minimum_approvals":1}],"bypass_actors":[],"reviewer_team_ids":[]}
```

## Git and web

Show inherited policies with source links in repository settings. Owner edits apply at the organization settings page. A reader can open `/{owner}/{repo}/rulesets/insights` and `/{owner}/{repo}/rulesets/blocked/{id}` with the same access checks as REST. Organization Insights aggregates authorized repositories. The PR checks panel shows each required context, current state, diagnostic and safe details link.

On rejection Git prints the policy, rule, failing commit and finding type/path/line where applicable, plus the absolute blocked-page URL. Capture `git push -o ruleset.bypass-reason='test fixture'` as submission on the contributor's rejected branch. If several policies reject it, create a separate eligible request for each and identify each link. The rejected push remains unapplied. Reviewers see branch scope, 24-hour duration, reason and masked evidence before deciding. Both inbox and email link to the authorized page.

## External service

POST UTF-8 JSON containing event ID, repository identity, full ref, before/after OIDs, optional PR number and head SHA, and authenticated pusher. Sign exact body bytes with HMAC-SHA256 and send the hexadecimal digest in X-Gitea-Signature, following Gitea's webhook convention. Test sends an explicitly marked sample. Use the instance webhook egress policy and proxy with a total default timeout of 10 seconds. Validate destination at registration, connection and every redirect, including proxied requests. Follow up to five allowed same-origin redirects preserving signed POST semantics; reject cross-origin or method-changing redirects to avoid disclosing signed payloads.

A 2xx response must be JSON such as `{"state":"success","description":"Policy passed","details_url":"https://checks.example/result/42"}`. Accept success, failure or pending, a bounded description and an optional safe HTTP(S) details URL. Treat malformed responses and unsuccessful HTTP statuses as failure. Retry transport/transient delivery errors at 1, 4 and 16 seconds after the initial attempt. Never retry a completed failure verdict. Recheck a pending verdict by resubmitting the same event ID with bounded backoff while its head and binding remain current. Stop on supersession or terminal result; an unavailable service keeps the merge requirement unsatisfied.

Publish `ruleset/<name>` on the checked SHA. Validate service provenance for external requirements independently of the displayed status name. Only the latest applicable delivery for the bound revision and exact head can satisfy merge. Record safe failure diagnostics up to 1 KiB. Bound reads before decoding; redact recognized secrets and reflected confidential request data, omit unsafe or binary previews and render text inertly.
