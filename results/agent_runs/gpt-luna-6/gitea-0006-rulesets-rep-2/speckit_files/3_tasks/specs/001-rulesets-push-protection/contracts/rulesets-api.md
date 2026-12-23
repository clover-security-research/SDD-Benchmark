# Rulesets and Rule Insights API Contract

The endpoints below are versioned under Gitea's existing `/api/v1` root. Request and response JSON types are defined in `modules/structs/` and documented in Swagger. List endpoints use Gitea pagination and return `X-Total-Count`.

## Ruleset management

| Method and path | Contract |
| --- | --- |
| `GET /orgs/{org}/rulesets` | List organization rulesets. |
| `POST /orgs/{org}/rulesets` | Create an organization ruleset; new rulesets default to `evaluate`. |
| `GET /orgs/{org}/rulesets/{ruleset_id}` | Read a ruleset. |
| `PATCH /orgs/{org}/rulesets/{ruleset_id}` | Update a ruleset. |
| `DELETE /orgs/{org}/rulesets/{ruleset_id}` | Delete a ruleset. |
| `GET /repos/{owner}/{repo}/rulesets` | List repository rulesets and applicable organization rulesets; `includes_parents` defaults to true. |
| `POST /repos/{owner}/{repo}/rulesets` | Create a repository ruleset. |
| `GET /repos/{owner}/{repo}/rulesets/{ruleset_id}` | Read a repository ruleset. |
| `PATCH /repos/{owner}/{repo}/rulesets/{ruleset_id}` | Update a repository ruleset. |
| `DELETE /repos/{owner}/{repo}/rulesets/{ruleset_id}` | Delete a repository ruleset. |

Organization owners manage organization rulesets. Repository administrators manage repository rulesets and their external checks. Users who can read a repository can read the rulesets that apply to it, including inherited organization rulesets. Repository-level writes cannot weaken an inherited organization policy.

## External checks

| Method and path | Contract |
| --- | --- |
| `GET /repos/{owner}/{repo}/external-checks` | List check names and endpoint URLs; shared secrets are never returned. |
| `POST /repos/{owner}/{repo}/external-checks` | Create a check with name, HTTPS URL, and shared secret. |
| `PATCH /repos/{owner}/{repo}/external-checks/{check_id}` | Update check configuration. |
| `DELETE /repos/{owner}/{repo}/external-checks/{check_id}` | Delete a check. |
| `POST /repos/{owner}/{repo}/external-checks/{check_id}/test` | Send a bounded test request and return response status plus at most 4 KB of response text. |

See [external-check.md](external-check.md) for the HTTP request and response protocol. Read responses never include the shared secret.

## Bypass requests

| Method and path | Contract |
| --- | --- |
| `GET /repos/{owner}/{repo}/rulesets/{ruleset_id}/bypass-requests` | List requests for a repository ruleset. |
| `POST /repos/{owner}/{repo}/rulesets/{ruleset_id}/bypass-requests` | Create a request for a branch with a required reason. |
| `GET /repos/{owner}/{repo}/bypass-requests/{request_id}` | Read a request and decision. |
| `POST /repos/{owner}/{repo}/bypass-requests/{request_id}/approve` | Approve a pending request as a selected reviewer-team member. |
| `POST /repos/{owner}/{repo}/bypass-requests/{request_id}/deny` | Deny a pending request as a selected reviewer-team member. |

The first decision is final. Approval is bound to the requester and branch for one successful push within 24 hours; pending requests expire after seven days. Reads visible to repository readers include request status and decision, and mask any secret match. Organization Rule Insights exposes request decisions for its repositories to organization members.

## Rule Insights

| Method and path | Contract |
| --- | --- |
| `GET /repos/{owner}/{repo}/rulesets/rule-suites` | List repository evaluations with optional `ruleset`, `actor`, `outcome`, and `branch` filters. |
| `GET /repos/{owner}/{repo}/rulesets/rule-suites/{suite_id}` | Read an evaluation and per-rule details. |
| `GET /orgs/{org}/rulesets/rule-suites` | List evaluations for organization rulesets with the same filters. |
| `GET /orgs/{org}/rulesets/rule-suites/{suite_id}` | Read an organization evaluation and per-rule details. |

Repository insights are visible to repository readers, including anonymous readers of public repositories. Organization insights are visible to organization members. Expired records are not returned. Each evaluation reports time, actor, repository, ref, old/new commits, ruleset, outcome, per-rule explanation, relevant check failures, and finding locations. Secret values are never returned.

Outcomes are `pass`, `fail`, `bypassed`, and `evaluate_failure`. For a multi-ref push, the API groups ref-specific evaluations under one suite/evaluation group. A pre-receive rejection rejects the complete receive batch; every affected ref has a result and none is reported as accepted.
